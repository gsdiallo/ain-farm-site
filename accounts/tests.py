from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import CustomerProfile, ProAccount


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", DEMO_MODE=True)
class AccountFlowTests(TestCase):
    def setUp(self):
        cache.clear()
        self.signup_data = {
            "first_name": "Awa", "last_name": "Ndiaye", "email": "Awa@Example.test",
            "phone": "+221 77 000 00 01", "password1": "UnMotDePasse!2026",
            "password2": "UnMotDePasse!2026", "terms": "on", "website": "",
        }

    def test_signup_creates_profile_and_logs_in(self):
        response = self.client.post(reverse("accounts:signup"), self.signup_data)
        self.assertRedirects(response, reverse("accounts:dashboard"))
        user = get_user_model().objects.get()
        self.assertEqual(user.username, "awa@example.test")
        self.assertEqual(user.email, "awa@example.test")
        self.assertEqual(user.first_name, "Awa")
        self.assertEqual(CustomerProfile.objects.get(user=user).phone, "+221 77 000 00 01")
        self.assertEqual(self.client.get(reverse("accounts:dashboard")).status_code, 200)

    def test_duplicate_email_is_rejected(self):
        self.client.post(reverse("accounts:signup"), self.signup_data)
        self.client.post(reverse("accounts:logout"))
        cache.clear()
        duplicate = {**self.signup_data, "first_name": "Autre", "password1": "AutreMotDePasse!2026", "password2": "AutreMotDePasse!2026"}
        response = self.client.post(reverse("accounts:signup"), duplicate)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(get_user_model().objects.count(), 1)
        self.assertContains(response, "Un compte existe déjà avec cette adresse")

    def test_login_is_case_insensitive_on_email(self):
        self.client.post(reverse("accounts:signup"), self.signup_data)
        self.client.post(reverse("accounts:logout"))
        cache.clear()
        response = self.client.post(reverse("accounts:login"), {"username": "AWA@EXAMPLE.TEST", "password": "UnMotDePasse!2026"})
        self.assertRedirects(response, reverse("accounts:dashboard"))
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 200)

    def test_profile_can_be_updated(self):
        self.client.post(reverse("accounts:signup"), self.signup_data)
        response = self.client.post(reverse("accounts:profile"), {
            "first_name": "Awa", "last_name": "Fall", "email": "awa@example.test",
            "phone": "+221 77 000 00 09", "address": "Rue 18", "city": "Dakar",
        })
        self.assertRedirects(response, reverse("accounts:profile"))
        user = get_user_model().objects.get()
        self.assertEqual(user.last_name, "Fall")
        profile = CustomerProfile.objects.get(user=user)
        self.assertEqual(profile.city, "Dakar")
        self.assertEqual(profile.phone, "+221 77 000 00 09")

    def test_professional_application_is_saved_as_pending(self):
        self.client.post(reverse("accounts:signup"), self.signup_data)
        response = self.client.post(reverse("accounts:pro_account"), {
            "company_name": "Teranga Table", "contact_name": "Awa Ndiaye", "phone": "+221 77 000 00 01",
            "business_type": "restaurant", "estimated_volume": "80 kg par semaine",
            "products_needed": "Tomates et piments",
        })
        self.assertRedirects(response, reverse("accounts:pro_account"))
        pro = ProAccount.objects.get(user__email="awa@example.test")
        self.assertEqual(pro.status, ProAccount.Status.PENDING)
        self.assertEqual(pro.company_name, "Teranga Table")

    def test_order_detail_is_private_to_its_owner(self):
        owner = get_user_model().objects.create_user(username="owner@example.test", email="owner@example.test", password="Test12345!")
        other = get_user_model().objects.create_user(username="other@example.test", email="other@example.test", password="Test12345!")
        from datetime import timedelta

        from django.utils import timezone

        from commerce.models import Order

        created = Order.objects.create(
            user=owner, first_name="Awa", last_name="Ndiaye", email="owner@example.test", phone="+221 77 000 00 01",
            delivery_date=timezone.localdate() + timedelta(days=1), payment_method=Order.PaymentMethod.COD,
        )
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("accounts:order_detail", args=[created.ref])).status_code, 404)
        self.client.force_login(owner)
        self.assertEqual(self.client.get(reverse("accounts:order_detail", args=[created.ref])).status_code, 200)
