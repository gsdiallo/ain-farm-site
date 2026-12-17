import json

from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.ratelimit import rate_limited

from .engine import answer_question, normalize
from .models import GuideQuestion, GuideVote


MAX_QUESTION_LENGTH = 500


def _json_error(message, status=400, code="bad_request"):
    return JsonResponse({"ok": False, "error": message, "code": code}, status=status)


def _read_payload(request):
    """Lit un petit corps JSON uniquement (pas de formulaire ni de fichier)."""
    if len(request.body) > 8192:
        return None
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _record_question(question, normalized, result):
    """Agrège les questions sans enregistrer d’adresse IP ni d’identité."""
    now = timezone.now()
    matched = result.get("matched_entry")
    answered = bool(result.get("answered"))
    with transaction.atomic():
        record = (
            GuideQuestion.objects.select_for_update()
            .filter(normalized_question=normalized[:400])
            .first()
        )
        if record is None:
            record = GuideQuestion.objects.create(
                normalized_question=normalized[:400],
                question=question[:MAX_QUESTION_LENGTH],
                matched_entry=matched,
                was_answered=answered,
                first_asked_at=now,
                last_asked_at=now,
            )
        else:
            record.question = question[:MAX_QUESTION_LENGTH]
            record.matched_entry = matched if matched is not None else record.matched_entry
            record.was_answered = record.was_answered or answered
            record.times_asked += 1
            record.last_asked_at = now
            record.save(
                update_fields=[
                    "question", "matched_entry", "was_answered", "times_asked", "last_asked_at",
                ]
            )
    return record


@require_POST
def ask(request):
    """Répond à une question du guide ; le moteur reste local, sans API d’IA."""
    if rate_limited(request, "guide-ask", limit=60, window=3600):
        return _json_error(
            "Vous avez posé beaucoup de questions. Réessayez dans un moment ou écrivez à l’équipe.",
            status=429,
            code="rate_limited",
        )

    payload = _read_payload(request)
    if payload is None:
        return _json_error("Requête invalide.")
    raw_question = payload.get("question")
    if not isinstance(raw_question, str):
        return _json_error("Posez votre question en quelques mots.")
    question = " ".join(raw_question.split())
    if not question:
        return _json_error("Écrivez une question pour commencer.")
    if len(question) > MAX_QUESTION_LENGTH:
        return _json_error(
            f"Votre question est trop longue ({MAX_QUESTION_LENGTH} caractères maximum).",
            code="too_long",
        )

    normalized = normalize(question)
    result = answer_question(question)
    record = _record_question(question, normalized, result)
    result.pop("matched_entry", None)
    result.update(
        {
            "ok": True,
            "question": question,
            "question_id": record.pk,
            "suggestions": result.get("suggestions", []),
        }
    )
    return JsonResponse(result)


@require_POST
def vote(request):
    """Enregistre un avis utile / à améliorer, une seule fois par session."""
    if rate_limited(request, "guide-vote", limit=30, window=3600):
        return _json_error("Trop d’avis envoyés. Merci de réessayer plus tard.", status=429)
    payload = _read_payload(request)
    if payload is None:
        return _json_error("Requête invalide.")
    try:
        question_id = int(payload.get("question_id"))
    except (TypeError, ValueError):
        return _json_error("Réponse inconnue.")
    value = payload.get("value")
    if value not in {GuideVote.Value.HELPFUL, GuideVote.Value.UNHELPFUL}:
        return _json_error("Avis invalide.")
    try:
        record = GuideQuestion.objects.get(pk=question_id)
    except GuideQuestion.DoesNotExist:
        return _json_error("Réponse inconnue.", status=404)

    voted = list(request.session.get("guide_voted_questions", []))
    if record.pk in voted:
        return JsonResponse({"ok": True, "already_voted": True})
    GuideVote.objects.create(question=record, value=value)
    voted.append(record.pk)
    request.session["guide_voted_questions"] = voted[-50:]
    return JsonResponse({"ok": True, "already_voted": False})
