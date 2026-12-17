from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from catalog.models import Lot, Product

from .models import ContactMessage, EditorialPage, HarvestAlert, NewsPost


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEMO_MODE=True,
    SITE_URL="https://ainfarm.test",
)
class PublicSiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def setUp(self):
        cache.clear()

    def test_key_public_pages_render(self):
        post = NewsPost.objects.filter(is_published=True).first()
        lot = Lot.objects.filter(is_published=True).first()
        names = ["home", "la_ferme", "qualite", "news_list", "traceability_home", "calendar", "contact", "sitemap_page"]
        for name in names:
            with self.subTest(page=name):
                response = self.client.get(reverse(f"core:{name}"))
                self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get(post.get_absolute_url()).status_code, 200)
        self.assertEqual(self.client.get(reverse("core:traceability_lot", args=[lot.code])).status_code, 200)

    def test_legal_pages_are_available(self):
        self.assertEqual(EditorialPage.objects.filter(is_published=True).count(), 6)
        for name in ("legal_notice", "terms", "privacy", "editorial_page"):
            with self.subTest(page=name):
                if name == "editorial_page":
                    page = EditorialPage.objects.get(slug="la-ferme")
                    response = self.client.get(reverse("core:editorial_page", args=[page.slug]))
                else:
                    response = self.client.get(reverse(f"core:{name}"))
                self.assertEqual(response.status_code, 200)

    def test_lot_qr_is_a_png(self):
        lot = Lot.objects.filter(is_published=True).first()
        response = self.client.get(reverse("core:traceability_qr", args=[lot.code]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertTrue(response.content.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_traceability_lookup_redirects_to_published_lot(self):
        lot = Lot.objects.filter(is_published=True).first()
        response = self.client.get(reverse("core:traceability_home"), {"code": lot.code.lower()})
        self.assertRedirects(response, reverse("core:traceability_lot", args=[lot.code]), fetch_redirect_response=False)

    def test_unknown_lot_is_a_404(self):
        response = self.client.get(reverse("core:traceability_lot", args=["CODE-INCONNU"]))
        self.assertEqual(response.status_code, 404)

    def test_harvest_alert_is_recorded_once(self):
        product = Product.objects.filter(is_available=True).first()
        url = reverse("core:harvest_alert_subscribe")
        payload = {"email": "Alerte@Example.test", "product": str(product.pk), "website": ""}
        self.assertEqual(self.client.post(url, payload).status_code, 302)
        self.assertEqual(self.client.post(url, payload).status_code, 302)
        alert = HarvestAlert.objects.get()
        self.assertEqual(alert.email, "alerte@example.test")
        self.assertEqual(alert.product, product)

    def test_harvest_alert_allows_all_products(self):
        response = self.client.post(reverse("core:harvest_alert_subscribe"), {"email": "tous@example.test", "product": "", "website": ""})
        self.assertEqual(response.status_code, 302)
        self.assertIsNone(HarvestAlert.objects.get().product)

    def test_contact_message_is_created_and_honeypot_rejects_bots(self):
        url = reverse("core:contact")
        payload = {
            "name": "Awa Ndiaye", "email": "AWA@example.test", "phone": "+221 77 000 00 01",
            "subject": "Une question", "message": "Bonjour, je souhaite des informations sur vos paniers.",
            "website": "",
        }
        self.assertEqual(self.client.post(url, payload).status_code, 302)
        message = ContactMessage.objects.get()
        self.assertEqual(message.email, "awa@example.test")
        self.assertEqual(message.status, ContactMessage.Status.NEW)
        self.assertFalse(self.client.post(url, {**payload, "website": "http://spam.example"}).status_code == 500)
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_robots_and_sitemap(self):
        robots = self.client.get(reverse("core:robots_txt"))
        self.assertEqual(robots.status_code, 200)
        self.assertIn("Sitemap: https://ainfarm.test/sitemap.xml", robots.content.decode())
        sitemap = self.client.get(reverse("sitemap"))
        self.assertEqual(sitemap.status_code, 200)
        self.assertIn(b"<urlset", sitemap.content)

    def test_protected_dashboards_require_login(self):
        self.assertEqual(self.client.get(reverse("core:dashboard")).status_code, 302)
        self.assertEqual(self.client.get(reverse("accounts:dashboard")).status_code, 302)

    def test_health_endpoint_answers(self):
        response = self.client.get(reverse("core:health"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("status", response.json())
