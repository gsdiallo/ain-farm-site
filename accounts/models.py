from django.conf import settings
from django.db import models


class CustomerProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    phone = models.CharField("Téléphone", max_length=40, blank=True)
    address = models.CharField("Adresse", max_length=200, blank=True)
    city = models.CharField("Ville", max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Profil client"
        verbose_name_plural = "Profils clients"

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class ProAccount(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "En attente de validation"
        APPROVED = "approved", "Validé"
        REJECTED = "rejected", "Refusé"

    class BusinessType(models.TextChoices):
        RESTAURANT = "restaurant", "Restaurant, hôtel ou cantine"
        WHOLESALER = "grossiste", "Grossiste ou revendeur"
        TRANSFORMER = "transformateur", "Transformateur ou autre professionnel"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pro_account")
    company_name = models.CharField("Raison sociale", max_length=150)
    contact_name = models.CharField("Contact principal", max_length=120)
    phone = models.CharField("Téléphone", max_length=40)
    business_type = models.CharField("Type de professionnel", max_length=20, choices=BusinessType.choices)
    estimated_volume = models.CharField("Volume mensuel estimé", max_length=120)
    products_needed = models.TextField("Produits recherchés", blank=True)
    status = models.CharField("Statut", max_length=12, choices=Status.choices, default=Status.PENDING)
    reviewed_at = models.DateTimeField("Revu le", null=True, blank=True)
    created_at = models.DateTimeField("Demandé le", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Compte professionnel"
        verbose_name_plural = "Comptes professionnels"

    def __str__(self):
        return f"{self.company_name} ({self.get_status_display()})"

    @property
    def is_approved(self):
        return self.status == self.Status.APPROVED
