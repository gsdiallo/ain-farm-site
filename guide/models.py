from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone


class GuideEntry(models.Model):
    """Une connaissance du guide : une question, ses déclencheurs et sa réponse."""

    class Pose(models.TextChoices):
        WELCOME = "welcome", "Accueil — salue"
        STANDARD = "standard", "Standard — debout"
        THINKING = "thinking", "Réflexion — main au menton"
        POINTING = "pointing", "Orientation — désigne"
        PRESENTING = "presenting", "Présentation — tablette"
        CONFIRM = "confirm", "Confirmation — pouce levé"

    class AnswerMode(models.TextChoices):
        EDITORIAL = "editorial", "Réponse rédigée"
        CATALOG = "catalog", "Catalogue en direct"
        SEASON = "season", "Produits de saison en direct"
        DELIVERY = "delivery", "Zones de livraison en direct"
        CONTACT = "contact", "Coordonnées en direct"

    slug = models.SlugField("Identifiant", unique=True)
    question = models.CharField("Question type", max_length=180)
    short_label = models.CharField(
        "Libellé de suggestion",
        max_length=48,
        blank=True,
        help_text="Texte court affiché dans les suggestions de l’accueil, par exemple « Livraison ». Laisser vide pour ne pas proposer cette fiche en suggestion.",
    )
    keywords = models.TextField(
        "Mots-clés et formulations",
        help_text="Séparez les formulations par des virgules ou des retours à la ligne. Ex. : livraison, livrez-vous, frais de port, Dakar",
    )
    answer = models.TextField(
        "Réponse rédigée",
        blank=True,
        help_text=(
            "Pour une réponse rédigée : votre texte, paragraphes séparés par une ligne vide. "
            "Pour les modes « en direct », ce texte est affiché en introduction avant la liste générée automatiquement."
        ),
    )
    answer_mode = models.CharField(
        "Mode de réponse",
        max_length=16,
        choices=AnswerMode.choices,
        default=AnswerMode.EDITORIAL,
    )
    cta_label = models.CharField("Libellé du bouton d’action", max_length=60, blank=True)
    cta_url = models.CharField(
        "Lien du bouton d’action",
        max_length=240,
        blank=True,
        help_text="Chemin relatif du site (/produits/) ou adresse https:// complète.",
    )
    pose = models.CharField("Pose du guide", max_length=16, choices=Pose.choices, default=Pose.STANDARD)
    is_active = models.BooleanField("Active", default=True)
    order = models.PositiveSmallIntegerField("Ordre", default=0)
    updated_at = models.DateTimeField("Mise à jour", auto_now=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "connaissance du guide"
        verbose_name_plural = "connaissances du guide"

    def __str__(self):
        return self.short_label or self.question

    def get_absolute_url(self):
        return reverse("admin:guide_guideentry_change", args=[self.pk])

    def clean(self):
        errors = {}
        if not self.keywords.strip():
            errors["keywords"] = "Indiquez au moins une formulation pour déclencher cette réponse."
        if self.answer_mode == self.AnswerMode.EDITORIAL and not self.answer.strip():
            errors["answer"] = "Une réponse rédigée est nécessaire dans ce mode."
        if bool(self.cta_label.strip()) != bool(self.cta_url.strip()):
            errors["cta_label"] = "Le bouton d’action doit avoir à la fois un libellé et un lien."
        if self.cta_url:
            from .engine import is_safe_action_url

            if not is_safe_action_url(self.cta_url):
                errors["cta_url"] = "Utilisez un chemin commençant par / ou une adresse https:// (http:// accepté en développement)."
        if errors:
            raise ValidationError(errors)

    @property
    def keyword_list(self):
        return [
            part.strip()
            for part in self.keywords.replace("\r", "\n").replace("\n", ",").split(",")
            if part.strip()
        ]


class GuideQuestion(models.Model):
    """Journal agrégé et sans identité des questions posées au guide."""

    normalized_question = models.CharField("Question normalisée", max_length=400, unique=True)
    question = models.CharField("Dernière formulation", max_length=500)
    matched_entry = models.ForeignKey(
        GuideEntry,
        verbose_name="Connaissance utilisée",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="asked_questions",
    )
    was_answered = models.BooleanField("A reçu une réponse", default=False)
    times_asked = models.PositiveIntegerField("Nombre de demandes", default=1)
    first_asked_at = models.DateTimeField("Première demande", auto_now_add=True)
    last_asked_at = models.DateTimeField("Dernière demande", default=timezone.now)

    class Meta:
        ordering = ["-last_asked_at"]
        verbose_name = "question posée au guide"
        verbose_name_plural = "questions posées au guide"

    def __str__(self):
        return self.question


class GuideVote(models.Model):
    """Retour utile / à améliorer sur une réponse, sans conserver l’utilisateur."""

    class Value(models.TextChoices):
        HELPFUL = "helpful", "Utile"
        UNHELPFUL = "unhelpful", "À améliorer"

    question = models.ForeignKey(
        GuideQuestion,
        verbose_name="Question",
        on_delete=models.CASCADE,
        related_name="votes",
        null=True,
        blank=True,
    )
    value = models.CharField("Avis", max_length=12, choices=Value.choices)
    created_at = models.DateTimeField("Reçu le", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "avis sur une réponse"
        verbose_name_plural = "avis sur les réponses"

    def __str__(self):
        return f"{self.get_value_display()} — {self.question_id or 'question inconnue'}"
