import json
from unittest.mock import patch

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from catalog.models import Category, Product
from core.models import SiteConfig

from .engine import answer_question, normalize
from .knowledge import DEFAULT_ENTRIES, seed_entries
from .models import GuideEntry, GuideQuestion, GuideVote


class GuideEngineTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        seed_entries()
        category = Category.objects.create(name="Légumes-fruits", slug="legumes-fruits")
        Product.objects.create(
            category=category,
            name="Tomate fraîche",
            slug="tomate-fraiche",
            tagline="Charnue, juteuse, cueillie à point.",
            description="La tomate de nos paniers.",
            price_xof=800,
            unit="kg",
            min_quantity="0.5",
            step_quantity="0.5",
            stock_quantity="12.0",
            is_available=True,
            season_start=11,
            season_end=5,
            season_label="Novembre → Mai",
            conservation="Hors du réfrigérateur, dans un endroit frais et ventilé.",
        )

    def test_greeting_and_thanks_use_the_welcome_and_confirm_poses(self):
        hello = answer_question("Bonjour !")
        thanks = answer_question("Merci beaucoup")
        self.assertEqual(hello["topic"], "bonjour")
        self.assertEqual(hello["pose"], "welcome")
        self.assertEqual(thanks["topic"], "merci")
        self.assertEqual(thanks["pose"], "confirm")
        self.assertTrue(hello["answered"] and thanks["answered"])

    def test_product_answer_is_built_from_live_catalogue_data(self):
        result = answer_question("Combien coûte la tomate ?")
        text = "\n".join(result["answer"])
        self.assertEqual(result["topic"], "produit")
        self.assertIn("Tomate fraîche", text)
        self.assertIn("800 FCFA", text)
        self.assertIn("12", text)
        self.assertEqual(result["pose"], "pointing")
        self.assertTrue(result["cta"]["url"].startswith("/produits/"))

    def test_product_priority_beats_generic_catalogue_question(self):
        result = answer_question("Avez-vous de la tomate en stock ?")
        self.assertEqual(result["topic"], "produit")

    def test_sensitive_bio_question_never_claims_a_missing_certification(self):
        result = answer_question("Vos produits sont-ils bio ?")
        text = " ".join(result["answer"]).lower()
        self.assertEqual(result["topic"], "bio")
        self.assertIn("aucune certification biologique", text)
        self.assertNotIn("certifiés bio", text)

    def test_unknown_question_fails_safely_towards_contact(self):
        result = answer_question("Quel est le prix du poisson ?")
        self.assertFalse(result["answered"])
        self.assertEqual(result["topic"], "inconnu")
        self.assertEqual(result["pose"], "thinking")
        self.assertEqual(result["cta"]["url"], "/contact/")

    def test_normalization_removes_accents_case_and_extra_spaces(self):
        normalized = normalize("  Où   LIVREZ-vous ?  ")
        self.assertEqual(normalized, "ou livrez vous")
        self.assertNotIn("  ", normalized)

    def test_entry_validation_rejects_an_incomplete_cta(self):
        entry = GuideEntry(
            question="Question test",
            slug="question-test",
            keywords="valide",
            answer="Réponse de test.",
            cta_label="En savoir plus",
            cta_url="",
        )
        with self.assertRaises(ValidationError):
            entry.full_clean()

    def test_seed_command_is_idempotent(self):
        count_before = GuideEntry.objects.count()
        call_command("seed_guide", verbosity=0)
        call_command("seed_guide", verbosity=0)
        self.assertEqual(GuideEntry.objects.count(), count_before)
        self.assertEqual(count_before, len(DEFAULT_ENTRIES))

    def test_enabled_home_renders_the_guide_and_disabled_home_does_not(self):
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="guide-dock"', count=1)
        self.assertContains(response, "Awaïdi")

        config = SiteConfig.get_solo()
        config.guide_enabled = False
        config.save(update_fields=["guide_enabled"])
        response = self.client.get(reverse("core:home"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "data-guide-ask-url")
        self.assertNotContains(response, "guide-intro-title")


class GuideApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        seed_entries()

    def setUp(self):
        cache.clear()
        self.ask_url = reverse("guide:ask")
        self.vote_url = reverse("guide:vote")

    def post_json(self, url, payload):
        return self.client.post(
            url,
            data=json.dumps(payload),
            content_type="application/json",
        )

    def test_ask_returns_a_structured_answer_and_aggregates_the_question(self):
        first = self.post_json(self.ask_url, {"question": "Où livrez-vous ?"})
        second = self.post_json(self.ask_url, {"question": "  où   livrez-vous ? "})
        self.assertEqual(first.status_code, 200)
        payload = first.json()
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["topic"], "livraison")
        self.assertTrue(payload["answer"])
        self.assertIsInstance(payload["suggestions"], list)
        self.assertEqual(payload["pose"], "pointing")
        self.assertNotIn("matched_entry", payload)

        self.assertEqual(second.status_code, 200)
        self.assertEqual(payload["question_id"], second.json()["question_id"])
        record = GuideQuestion.objects.get()
        self.assertEqual(record.times_asked, 2)
        self.assertTrue(record.was_answered)

    def test_asks_do_not_store_any_ip_or_session_identifier(self):
        self.post_json(self.ask_url, {"question": "Qui est AIN Farm ?"})
        record = GuideQuestion.objects.get()
        field_names = {field.name for field in record._meta.fields}
        for forbidden in ("ip", "ip_address", "session", "session_key", "user", "email"):
            self.assertNotIn(forbidden, field_names)

    def test_ask_rejects_invalid_payloads_without_creating_a_record(self):
        self.assertEqual(self.post_json(self.ask_url, {"question": "   "}).status_code, 400)
        self.assertEqual(self.post_json(self.ask_url, {"question": 42}).status_code, 400)
        self.assertEqual(self.post_json(self.ask_url, ["bonjour"]).status_code, 400)
        too_long = self.post_json(self.ask_url, {"question": "a" * 501})
        self.assertEqual(too_long.status_code, 400)
        self.assertEqual(too_long.json()["code"], "too_long")
        malformed = self.client.post(self.ask_url, data="{", content_type="application/json")
        self.assertEqual(malformed.status_code, 400)
        self.assertEqual(GuideQuestion.objects.count(), 0)

    def test_ask_and_vote_only_accept_post(self):
        self.assertEqual(self.client.get(self.ask_url).status_code, 405)
        self.assertEqual(self.client.get(self.vote_url).status_code, 405)

    def test_vote_is_recorded_once_per_session(self):
        ask = self.post_json(self.ask_url, {"question": "Comment fonctionne la traçabilité ?"}).json()
        first = self.post_json(self.vote_url, {"question_id": ask["question_id"], "value": "helpful"})
        second = self.post_json(self.vote_url, {"question_id": ask["question_id"], "value": "unhelpful"})
        self.assertEqual(first.status_code, 200)
        self.assertFalse(first.json()["already_voted"])
        self.assertTrue(second.json()["already_voted"])
        self.assertEqual(GuideVote.objects.count(), 1)
        self.assertEqual(GuideVote.objects.get().value, "helpful")

    def test_vote_rejects_invalid_value_or_unknown_question(self):
        ask = self.post_json(self.ask_url, {"question": "Bonjour"}).json()
        invalid = self.post_json(self.vote_url, {"question_id": ask["question_id"], "value": "love"})
        self.assertEqual(invalid.status_code, 400)
        missing = self.post_json(self.vote_url, {"question_id": 999999, "value": "helpful"})
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(GuideVote.objects.count(), 0)

    def test_ask_rate_limit_returns_429_after_sixty_requests(self):
        payload = {"question": "Bonjour"}
        for _ in range(60):
            self.assertEqual(self.post_json(self.ask_url, payload).status_code, 200)
        blocked = self.post_json(self.ask_url, payload)
        self.assertEqual(blocked.status_code, 429)
        self.assertEqual(blocked.json()["code"], "rate_limited")

    def test_rate_limit_uses_the_configured_counter(self):
        with patch("guide.views.rate_limited", return_value=True) as mocked:
            response = self.post_json(self.ask_url, {"question": "Bonjour"})
        self.assertEqual(response.status_code, 429)
        mocked.assert_called_once()
