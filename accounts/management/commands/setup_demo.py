"""Crée (ou remet à zéro) les comptes de démonstration, sans données réelles."""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django_otp.plugins.otp_totp.models import TOTPDevice

from accounts.models import CustomerProfile, ProAccount


class Command(BaseCommand):
    help = "Crée les comptes de démonstration client, professionnel et administrateur (2FA)."

    def add_arguments(self, parser):
        parser.add_argument("--password", default="AinFarm!2026", help="Mot de passe des comptes de démonstration.")

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        password = options["password"]

        def make_user(email, first_name, last_name, **extra):
            user, _ = User.objects.get_or_create(username=email, defaults={"email": email})
            user.email = email
            user.first_name = first_name
            user.last_name = last_name
            for key, value in extra.items():
                setattr(user, key, value)
            user.set_password(password)
            user.save()
            return user

        customer = make_user("awa.client@ainfarm.demo", "Awa", "Ndiaye")
        profile, _ = CustomerProfile.objects.get_or_create(user=customer)
        profile.phone = "+221 77 000 00 01"
        profile.address = "Résidence des Niayes, appartement 12"
        profile.city = "Dakar"
        profile.save()

        pro_user = make_user("teranga.pro@ainfarm.demo", "Moussa", "Diop")
        CustomerProfile.objects.get_or_create(user=pro_user)
        ProAccount.objects.update_or_create(
            user=pro_user,
            defaults={
                "company_name": "Teranga Table",
                "contact_name": "Moussa Diop",
                "phone": "+221 77 000 00 02",
                "business_type": ProAccount.BusinessType.RESTAURANT,
                "estimated_volume": "80 à 120 kg par semaine",
                "products_needed": "Tomates, oignons, piments et gombos pour la carte de saison.",
                "status": ProAccount.Status.APPROVED,
            },
        )

        admin = make_user(
            "admin@ainfarm.demo", "Aminata", "Fall",
            is_staff=True, is_superuser=True,
        )
        device, _ = TOTPDevice.objects.get_or_create(
            user=admin, name="Démonstration — application d’authentification",
            defaults={"confirmed": True},
        )
        if not device.confirmed:
            device.confirmed = True
            device.save(update_fields=["confirmed"])

        self.stdout.write(self.style.SUCCESS("Comptes de démonstration prêts :"))
        self.stdout.write(f"  Client       : awa.client@ainfarm.demo / {password}")
        self.stdout.write(f"  Professionnel: teranga.pro@ainfarm.demo / {password} (demande validée)")
        self.stdout.write(f"  Administrateur: admin@ainfarm.demo / {password}")
        self.stdout.write(f"  Secret TOTP (hex, pour DEMO_TOTP_HEX) : {device.key}")
        self.stdout.write("  Ajoutez ce secret dans une application TOTP (Google Authenticator, Aegis, 1Password…).")
        self.stdout.write("  Les mots de passe et ce secret sont uniquement destinés à la démonstration locale.")
