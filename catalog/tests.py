from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Product


class CatalogModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Légumes-fruits", slug="legumes-fruits", order=1)
        cls.product = Product.objects.create(
            category=cls.category,
            name="Tomate fraîche",
            slug="tomate-fraiche",
            tagline="Charnue et juteuse.",
            description="Une tomate de saison.",
            unit="kg",
            price_xof=800,
            pro_price_xof=650,
            stock_quantity=Decimal("10"),
            min_quantity=Decimal("0.5"),
            step_quantity=Decimal("0.5"),
            season_start=11,
            season_end=5,
            illustration="tomate",
            featured=True,
        )

    def test_public_and_pro_prices(self):
        self.assertEqual(self.product.price_for(), 800)
        self.assertEqual(self.product.price_for(is_pro=True), 650)
        self.assertEqual(self.product.pro_saving_percent, 19)

    def test_season_can_wrap_across_the_new_year(self):
        self.assertEqual(self.product.season_months, [11, 12, 1, 2, 3, 4, 5])

    def test_status_follows_stock_and_availability(self):
        self.assertEqual(self.product.status_key, "in_stock")
        self.assertTrue(self.product.can_order)
        self.product.is_preorder = True
        self.assertEqual(self.product.status_key, "preorder")
        self.assertTrue(self.product.can_order)
        self.product.stock_quantity = Decimal("0")
        self.assertEqual(self.product.status_key, "out_of_stock")
        self.assertFalse(self.product.can_order)
        self.product.stock_quantity = Decimal("2")
        self.product.is_available = False
        self.assertEqual(self.product.status_key, "coming_soon")
        self.assertFalse(self.product.can_order)

    def test_listing_and_detail_pages_render_the_product(self):
        listing = self.client.get(reverse("catalog:product_list"))
        self.assertEqual(listing.status_code, 200)
        self.assertContains(listing, "Tomate fraîche")
        detail = self.client.get(self.product.get_absolute_url())
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "800 FCFA")

    def test_unknown_product_returns_404(self):
        response = self.client.get(reverse("catalog:product_detail", args=["inconnu"]))
        self.assertEqual(response.status_code, 404)

    def test_in_season_depends_on_current_month(self):
        today = timezone.localdate()
        self.product.season_start = self.product.season_end = today.month
        self.assertTrue(self.product.is_in_season)
