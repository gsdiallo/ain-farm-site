from decimal import Decimal

from django.test import TestCase, override_settings
from django.urls import reverse

from catalog.models import Category, Product


@override_settings(ERP_API_TOKEN="jeton-de-test")
class StockFeedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name="Légumes", slug="legumes")
        cls.tomato = Product.objects.create(
            category=category,
            name="Tomate fraîche",
            slug="tomate",
            tagline="Belle et ferme.",
            description="Tomate de saison.",
            unit="kg",
            price_xof=1000,
            stock_quantity=Decimal("4.5"),
            min_quantity=Decimal("0.5"),
            step_quantity=Decimal("0.5"),
            illustration="tomate",
        )
        Product.objects.create(
            category=category,
            name="Produit retiré",
            slug="produit-retire",
            tagline="Indisponible.",
            description="Ne doit pas apparaître dans le flux.",
            unit="kg",
            price_xof=1000,
            stock_quantity=Decimal("0"),
            is_available=False,
        )

    def test_token_is_required(self):
        response = self.client.get(reverse("api:stock_feed"))
        self.assertEqual(response.status_code, 401)
        response = self.client.get(reverse("api:stock_feed"), HTTP_AUTHORIZATION="Bearer mauvais-jeton")
        self.assertEqual(response.status_code, 401)

    def test_bearer_token_returns_available_products_only(self):
        response = self.client.get(
            reverse("api:stock_feed"),
            HTTP_AUTHORIZATION="Bearer jeton-de-test",
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["read_only"])
        self.assertEqual(payload["currency"], "XOF")
        self.assertEqual(payload["source"], "ain-farm-site")
        self.assertEqual([row["sku"] for row in payload["products"]], ["tomate"])
        self.assertEqual(payload["products"][0]["stock_quantity"], "4.50")
        self.assertTrue(payload["products"][0]["available_for_order"])
        # Le flux public vers l'ERP ne doit exposer aucune donnée client.
        self.assertNotIn("orders", payload)
        self.assertNotIn("customers", payload)

    def test_x_ain_secret_header_is_accepted(self):
        response = self.client.get(reverse("api:stock_feed"), HTTP_X_AIN_SECRET="jeton-de-test")
        self.assertEqual(response.status_code, 200)

    @override_settings(ERP_API_TOKEN="")
    def test_unconfigured_feed_is_unavailable(self):
        response = self.client.get(reverse("api:stock_feed"), HTTP_AUTHORIZATION="Bearer nimporte-quoi")
        self.assertEqual(response.status_code, 503)
