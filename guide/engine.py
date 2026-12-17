"""Moteur de réponse local du guide AIN Farm.

Le guide ne fait aucun appel à un modèle externe : il cherche la connaissance
la plus proche dans la base administrable, puis complète certaines réponses
avec les données réelles du catalogue, des zones de livraison et du site.
"""

from __future__ import annotations

import re
import unicodedata
from urllib.parse import urlparse

from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from catalog.models import Product
from commerce.models import DeliveryZone
from core.models import SiteConfig

from .models import GuideEntry


MONTH_NAMES = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]

STOPWORDS = {
    "a", "au", "aux", "avec", "ce", "ces", "dans", "de", "des", "du", "elle",
    "en", "est", "et", "eux", "il", "je", "la", "le", "les", "leur", "leurs",
    "lui", "ma", "mais", "me", "mes", "moi", "mon", "ne", "nos", "notre", "nous",
    "on", "ou", "par", "pas", "pour", "que", "quel", "quelle", "quelles", "quels",
    "qui", "sa", "se", "ses", "son", "sont", "sur", "ta", "te", "tes", "toi", "ton",
    "tu", "un", "une", "vos", "votre", "vous", "y", "d", "l", "s", "n", "j", "c",
}

PRODUCT_STOPWORDS = STOPWORDS | {
    "fermier", "fermiere", "fermiers", "fermieres", "frais", "fraiche", "fraiches",
    "entier", "entiere", "africaine", "africain", "mure", "mures", "vert", "verte",
    "kent", "frais", "produit", "produits", "vend", "vendez", "prix", "cout", "coute",
}

# Quelques formulations naturelles en plus du nom complet du produit.
# Les produits ajoutés plus tard dans l’administration restent interrogeables
# par leur nom et leur identifiant.
PRODUCT_ALIASES = {
    "oeufs-fermiers": ["oeufs", "oeuf", "plateau d'oeufs", "plateau de 30 oeufs", "plateau"],
    "poulet-fermier-entier": ["poulet fermier entier", "poulet fermier", "poulet entier", "poulet"],
    "cuisses-poulet-fermier": ["cuisses de poulet fermier", "cuisses de poulet", "cuisses"],
    "pintade-fermiere": ["pintade fermiere", "pintade"],
    "papaye-mure": ["papaye mûre", "papaye"],
    "mangue-kent": ["mangue kent", "mangue"],
    "tomate-fraiche": ["tomate fraîche", "tomates", "tomate"],
    "piment-frais": ["piment frais", "piment", "poivron"],
    "aubergine-africaine": ["aubergine africaine", "aubergines", "aubergine"],
    "oignon-frais": ["oignon frais", "oignons", "oignon"],
    "citron-vert": ["citron vert", "citrons verts", "citron", "lime"],
    "gombo-frais": ["gombo frais", "gombo"],
}

PRODUCT_CUES = {
    "prix", "combien", "cout", "coute", "coute", "tarif", "stock", "reste", "dispo",
    "disponible", "disponibles", "saison", "precommande", "precommander", "acheter",
    "commander", "commande", "vendre", "vendez", "poids", "kg", "unite", "unites",
    "conservation", "conserver", "besoin", "info", "infos", "detail", "details",
}

POLICY_CUES = {
    "bio", "biologique", "pesticide", "pesticides", "engrais", "traitement", "traitements",
    "intrant", "intrants", "certification", "certifie", "certifiee", "label",
    "livrer", "livrez", "livraison", "livreur", "retour", "remboursement", "rembourse",
    "annuler", "annulation", "facture", "factures", "recette", "recettes",
}


def normalize(text: str) -> str:
    """Minuscules, sans accents ni ponctuation, pour une recherche tolérante."""
    value = str(text or "").replace("œ", "oe").replace("Œ", "OE").replace("æ", "ae").replace("Æ", "AE")
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    value = value.lower().replace("'", " ").replace("’", " ")
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def _stem(word: str) -> str:
    if len(word) > 4 and word.endswith("s"):
        return word[:-1]
    return word


def _tokens(text: str) -> list[str]:
    return [_stem(token) for token in normalize(text).split() if len(token) >= 3 and token not in STOPWORDS]


def is_safe_action_url(url: str) -> bool:
    value = (url or "").strip()
    if not value or any(char.isspace() for char in value):
        return False
    if value.startswith("/") and not value.startswith("//"):
        return True
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _money(value: int) -> str:
    return f"{int(value):,}".replace(",", " ") + " FCFA"


def _clean_paragraphs(value: str) -> list[str]:
    return [part.strip() for part in (value or "").replace("\r\n", "\n").split("\n\n") if part.strip()]


def _phrase_score(normalized_query: str, phrase: str) -> int:
    """Score une formulation : phrase entière > expression présente > mots communs."""
    normalized_phrase = normalize(phrase)
    if not normalized_phrase:
        return 0
    if normalized_query == normalized_phrase:
        return 160 + min(len(normalized_phrase), 30)
    boundary = rf"(?<![a-z0-9]){re.escape(normalized_phrase)}(?![a-z0-9])"
    if re.search(boundary, normalized_query):
        return 58 + min(len(normalized_phrase), 35) + 8 * max(0, len(normalized_phrase.split()) - 1)
    query_tokens = set(_tokens(normalized_query))
    phrase_tokens = set(_tokens(normalized_phrase))
    if not query_tokens or not phrase_tokens:
        return 0
    overlap = query_tokens & phrase_tokens
    longest = max((len(word) for word in overlap), default=0)
    if len(overlap) >= 2 or (len(overlap) == 1 and longest >= 6):
        return 10 * len(overlap) + min(len(overlap), 2) * 3
    return 0


def _entry_score(entry: GuideEntry, normalized_query: str) -> int:
    phrases = [entry.question] + entry.keyword_list
    return max((_phrase_score(normalized_query, phrase) for phrase in phrases), default=0)


def _candidate_score(normalized_query: str, phrases: list[str]) -> int:
    score = 0
    query_tokens = set(_tokens(normalized_query))
    for phrase in phrases:
        normalized_phrase = normalize(phrase)
        if not normalized_phrase:
            continue
        boundary = rf"(?<![a-z0-9]){re.escape(normalized_phrase)}(?![a-z0-9])"
        if re.search(boundary, normalized_query):
            score = max(score, 90 + min(len(normalized_phrase), 40))
        else:
            phrase_tokens = {_stem(token) for token in normalized_phrase.split() if len(token) >= 3 and token not in PRODUCT_STOPWORDS}
            overlap = phrase_tokens & query_tokens
            if overlap:
                score = max(score, 18 * len(overlap) + 4 * min(len(overlap), 2))
    return score


def find_product(normalized_query: str) -> Product | None:
    """Repère un produit cité dans la question, sans confondre les variantes."""
    best_product = None
    best_score = 0
    products = list(Product.objects.filter(is_available=True).select_related("category")[:120])
    for product in products:
        phrases = [product.name, product.slug.replace("-", " ")]
        phrases.extend(PRODUCT_ALIASES.get(product.slug, []))
        # Le dernier mot du nom devient une formulation utile pour les nouveaux produits.
        name_tokens = [
            token for token in normalize(product.name).split()
            if len(token) >= 4 and token not in PRODUCT_STOPWORDS
        ]
        if name_tokens:
            phrases.append(name_tokens[0])
            if len(name_tokens) > 1:
                phrases.append(" ".join(name_tokens[:2]))
        score = _candidate_score(normalized_query, phrases)
        if score > best_score:
            best_score = score
            best_product = product
    return best_product if best_score >= 30 else None


def _product_availability(product: Product) -> str:
    if product.status_key == "in_stock":
        return f"Disponible en ce moment ({product.stock_display} {product.unit} au stock)."
    if product.status_key == "preorder":
        date_label = date_format(product.expected_harvest_date, "F Y") if product.expected_harvest_date else ""
        suffix = f" — récolte estimée en {date_label}" if date_label else ""
        return f"Proposé en précommande{suffix}."
    if product.status_key == "out_of_stock":
        return "Actuellement épuisé sur la boutique."
    return "Pas encore commercialisé."


def product_answer(product: Product) -> dict:
    price = _money(product.price_for(False))
    lines = [
        f"{product.name} — {product.tagline}",
        f"Prix : {price} / {product.unit}. {_product_availability(product)}",
    ]
    if product.season_label:
        lines.append(f"Saison indiquée : {product.season_label}.")
    if product.conservation:
        lines.append(f"Conservation : {product.conservation}")
    if product.pro_price_xof:
        lines.append(f"Un tarif professionnel est aussi prévu : {_money(product.pro_price_xof)} / {product.unit}.")
    return {
        "answer": lines,
        "pose": "pointing",
        "topic": "produit",
        "cta": {"label": f"Voir {product.name}", "url": product.get_absolute_url()},
        "matched_entry": None,
        "answered": True,
    }


def _live_answer(entry: GuideEntry) -> dict:
    mode = entry.answer_mode
    paragraphs = _clean_paragraphs(entry.answer)
    cta = {"label": entry.cta_label, "url": entry.cta_url} if entry.cta_label and entry.cta_url else None
    pose = entry.pose

    if mode == GuideEntry.AnswerMode.CATALOG:
        products = list(Product.objects.filter(is_available=True).select_related("category").order_by("category__order", "name")[:20])
        if not entry.answer.strip():
            paragraphs = ["Voici les produits actuellement proposés sur la boutique AIN Farm :"]
        if products:
            paragraphs.append("\n".join(
                f"• {product.name} — {_money(product.price_xof)} / {product.unit} · {product.status_label.lower()}"
                for product in products
            ))
            paragraphs.append("Les prix et disponibilités affichés peuvent évoluer ; la fiche du produit et le panier font foi.")
        else:
            paragraphs.append("Le catalogue est en cours de mise à jour. Revenez très bientôt ou écrivez-nous pour connaître les arrivages.")
        cta = cta or {"label": "Explorer le catalogue", "url": reverse("catalog:product_list")}
        pose = "presenting"

    elif mode == GuideEntry.AnswerMode.SEASON:
        today = timezone.localdate()
        month = MONTH_NAMES[today.month - 1]
        products = [
            product for product in Product.objects.filter(is_available=True).select_related("category").order_by("category__order", "name")[:120]
            if product.is_in_season
        ]
        if not entry.answer.strip():
            paragraphs = [f"En {month}, voici les produits de saison à la ferme :"]
        if products:
            paragraphs.append("\n".join(
                f"• {product.name} — {_money(product.price_xof)} / {product.unit} · {product.status_label.lower()}"
                for product in products
            ))
            paragraphs.append("La météo et le rythme des récoltes peuvent faire varier les quantités disponibles. Le calendrier complet donne les tendances des douze mois.")
        else:
            paragraphs.append(f"En {month}, aucun produit n’est annoncé comme étant de saison. Consultez le calendrier pour préparer vos prochaines envies.")
        cta = cta or {"label": "Voir le calendrier des récoltes", "url": reverse("core:calendar")}
        pose = "presenting"

    elif mode == GuideEntry.AnswerMode.DELIVERY:
        zones = list(DeliveryZone.objects.filter(is_active=True))
        if not entry.answer.strip():
            paragraphs = ["Voici les zones de livraison proposées :"]
        if zones:
            paragraphs.append("\n".join(
                f"• {zone.name} — {_money(zone.fee_xof)} · {zone.lead_time}"
                for zone in zones
            ))
        else:
            paragraphs.append("Les zones de livraison sont en cours de mise à jour. Écrivez-nous pour connaître les possibilités.")
        paragraphs.append("Le retrait à la ferme est gratuit. Les frais, la date et le créneau sont confirmés à l’étape « Réception » de la commande.")
        cta = cta or {"label": "Composer un panier", "url": reverse("catalog:product_list")}
        pose = "pointing"

    elif mode == GuideEntry.AnswerMode.CONTACT:
        site = SiteConfig.get_solo()
        if not entry.answer.strip():
            paragraphs = ["Voici comment joindre l’équipe AIN Farm :"]
        paragraphs.append(
            "\n".join([
                f"• E-mail : {site.contact_email}",
                f"• Téléphone : {site.contact_phone}",
                f"• Horaires : {site.opening_hours}",
                f"• Localisation : {site.contact_address}",
            ])
        )
        cta = cta or {"label": "Ouvrir le formulaire de contact", "url": reverse("core:contact")}
        pose = "standard"

    else:
        paragraphs = paragraphs or ["Cette connaissance n’a pas encore de réponse rédigée."]

    return {
        "answer": paragraphs,
        "pose": pose,
        "topic": entry.slug,
        "cta": cta,
        "matched_entry": entry,
        "answered": True,
    }


def _suggestions(exclude_slug: str | None = None) -> list[dict]:
    entries = list(
        GuideEntry.objects.filter(is_active=True, short_label__gt="")
        .exclude(slug="bonjour")
        .order_by("order", "id")[:12]
    )
    chosen = [entry for entry in entries if entry.slug != exclude_slug]
    return [{"label": entry.short_label, "question": entry.question} for entry in chosen[:4]]


def public_suggestions() -> list[dict]:
    """Suggestions d’accueil, tolérantes aux bases pas encore migrées."""
    try:
        return _suggestions()
    except Exception:
        return []


def _greeting_entry(entries: list[GuideEntry], normalized_query: str) -> GuideEntry | None:
    greetings = [entry for entry in entries if entry.slug in {"bonjour", "merci"}]
    if not greetings:
        return None
    best = max(greetings, key=lambda entry: _entry_score(entry, normalized_query))
    return best if _entry_score(best, normalized_query) > 0 else None


def _fallback(site: SiteConfig) -> dict:
    message = (getattr(site, "guide_fallback", "") or "").strip() or (
        "Je n’ai pas encore appris cela. Reformulez votre question ou écrivez directement à l’équipe : "
        "je préfère vous le dire plutôt qu’inventer."
    )
    return {
        "answer": [message],
        "pose": "thinking",
        "topic": "inconnu",
        "cta": {"label": "Écrire à l’équipe", "url": reverse("core:contact")},
        "matched_entry": None,
        "answered": False,
    }


def answer_question(question: str) -> dict:
    """Retourne la meilleure réponse disponible pour une question visiteur."""
    normalized_query = normalize(question)
    site = SiteConfig.get_solo()
    entries = list(GuideEntry.objects.filter(is_active=True))

    if not normalized_query:
        result = _fallback(site)
        result["suggestions"] = _suggestions()
        return result

    other_entries = [entry for entry in entries if entry.slug not in {"bonjour", "merci"}]
    scored = [(entry, _entry_score(entry, normalized_query)) for entry in other_entries]
    best_entry, best_score = max(scored, key=lambda pair: pair[1], default=(None, 0))
    if best_score < 12:
        best_entry, best_score = None, 0

    # Un produit précis et une question sur son prix, son stock ou sa saison :
    # la fiche produit complète la réponse plutôt qu’une liste générale.
    product = find_product(normalized_query)
    query_tokens = set(normalize(normalized_query).split())
    policy_question = bool(query_tokens & POLICY_CUES)
    product_cue = bool(query_tokens & PRODUCT_CUES)
    if product and not policy_question and (product_cue or best_score < 70):
        result = product_answer(product)
        result["suggestions"] = _suggestions()
        return result

    if best_entry is not None:
        if best_entry.answer_mode == GuideEntry.AnswerMode.EDITORIAL:
            result = {
                "answer": _clean_paragraphs(best_entry.answer) or [best_entry.question],
                "pose": best_entry.pose,
                "topic": best_entry.slug,
                "cta": (
                    {"label": best_entry.cta_label, "url": best_entry.cta_url}
                    if best_entry.cta_label and best_entry.cta_url and is_safe_action_url(best_entry.cta_url)
                    else None
                ),
                "matched_entry": best_entry,
                "answered": True,
            }
        else:
            result = _live_answer(best_entry)
        result["suggestions"] = _suggestions(exclude_slug=best_entry.slug)
        return result

    # Les politesses ne prennent la main que si aucune question métier n’a été reconnue.
    greeting = _greeting_entry(entries, normalized_query)
    if greeting is not None:
        return {
            "answer": _clean_paragraphs(greeting.answer) or [getattr(site, "guide_welcome", "")],
            "pose": greeting.pose,
            "topic": greeting.slug,
            "cta": (
                {"label": greeting.cta_label, "url": greeting.cta_url}
                if greeting.cta_label and greeting.cta_url and is_safe_action_url(greeting.cta_url)
                else None
            ),
            "matched_entry": greeting,
            "answered": True,
            "suggestions": _suggestions(),
        }

    result = _fallback(site)
    result["suggestions"] = _suggestions()
    return result
