from decimal import Decimal

from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone


class Category(models.Model):
    name = models.CharField("Nom", max_length=80, unique=True)
    slug = models.SlugField("Identifiant", unique=True)
    tagline = models.CharField("Accroche", max_length=160, blank=True)
    accent = models.CharField("Couleur d'accent (hex)", max_length=7, default="#6E7845")
    order = models.PositiveSmallIntegerField("Ordre", default=0)
    is_active = models.BooleanField("Active", default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(Category, verbose_name="Catégorie", on_delete=models.PROTECT, related_name="products")
    name = models.CharField("Nom du produit", max_length=120)
    slug = models.SlugField("Identifiant", unique=True)
    tagline = models.CharField("Accroche courte", max_length=160)
    description = models.TextField("Description")
    unit = models.CharField("Unité de vente", max_length=30, default="kg", help_text="Ex. kg, pièce, litre, botte, plateau")
    price_xof = models.PositiveIntegerField("Prix public (FCFA)")
    pro_price_xof = models.PositiveIntegerField("Tarif professionnel (FCFA)", null=True, blank=True, help_text="Laisser vide si aucun tarif pro spécifique.")
    stock_quantity = models.DecimalField("Stock / quota disponible", max_digits=10, decimal_places=2, default=0)
    min_quantity = models.DecimalField("Quantité minimale", max_digits=8, decimal_places=2, default=1)
    step_quantity = models.DecimalField("Pas de quantité", max_digits=8, decimal_places=2, default=1)
    season_start = models.PositiveSmallIntegerField("Premier mois de saison (1–12)", default=1)
    season_end = models.PositiveSmallIntegerField("Dernier mois de saison (1–12)", default=12)
    season_label = models.CharField("Libellé de saison", max_length=60, blank=True)
    is_available = models.BooleanField("Commercialisé", default=True, help_text="Décochez pour masquer la vente (bientôt disponible ou retiré).")
    is_preorder = models.BooleanField("Précommande", default=False)
    expected_harvest_date = models.DateField("Récolte prévue le", null=True, blank=True)
    deposit_percent = models.PositiveSmallIntegerField("Acompte précommande (%)", default=30)
    illustration = models.CharField(
        "Illustration de repli",
        max_length=80,
        default="tomate",
        help_text="Nom du visuel dans static/img/produits/ (ex. tomate, oignon, panier).",
    )
    image = models.ImageField("Photo réelle (optionnelle)", upload_to="produits/", blank=True)
    conservation = models.CharField("Conseil de conservation", max_length=240, blank=True)
    featured = models.BooleanField("Mis en avant", default=False)
    created_at = models.DateTimeField("Créé le", auto_now_add=True)
    updated_at = models.DateTimeField("Mis à jour le", auto_now=True)

    class Meta:
        ordering = ["-featured", "category__order", "name"]
        verbose_name = "Produit"
        verbose_name_plural = "Produits"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:product_detail", args=[self.slug])

    @property
    def is_poultry(self):
        """Vrai pour les produits de la basse-cour (catégorie Aviculture)."""
        return self.category.slug == "aviculture"

    @property
    def season_months(self):
        start, end = self.season_start, self.season_end
        if start <= end:
            return list(range(start, end + 1))
        return list(range(start, 13)) + list(range(1, end + 1))

    @property
    def is_in_season(self):
        return timezone.localdate().month in self.season_months

    @property
    def is_in_stock(self):
        return self.is_available and self.stock_quantity > 0

    @property
    def status_key(self):
        if not self.is_available:
            return "coming_soon"
        if self.stock_quantity <= 0:
            return "out_of_stock"
        if self.is_preorder:
            return "preorder"
        return "in_stock"

    @property
    def status_label(self):
        return {
            "coming_soon": "Bientôt disponible",
            "out_of_stock": "Épuisé",
            "preorder": "Précommande",
            "in_stock": "En stock",
        }[self.status_key]

    @property
    def can_order(self):
        return self.status_key in {"in_stock", "preorder"}

    def price_for(self, is_pro=False):
        if is_pro and self.pro_price_xof:
            return self.pro_price_xof
        return self.price_xof

    @property
    def display_image_url(self):
        """Photo réelle si elle a été déposée, sinon illustration éditoriale locale."""
        if self.image:
            return self.image.url
        return static(f"img/produits/{self.illustration}.svg")

    @property
    def pro_saving_percent(self):
        if self.pro_price_xof and self.price_xof and self.pro_price_xof < self.price_xof:
            return round((1 - self.pro_price_xof / self.price_xof) * 100)
        return 0

    @property
    def stock_display(self):
        value = self.stock_quantity
        if value == value.to_integral_value():
            return str(int(value))
        return f"{value.normalize():f}".replace(".", ",")

    @property
    def min_display(self):
        return self._format_quantity(self.min_quantity)

    @property
    def step_display(self):
        return self._format_quantity(self.step_quantity)

    @staticmethod
    def _format_quantity(value):
        return str(int(value)) if value == value.to_integral_value() else f"{value.normalize():f}".replace(".", ",")

    def clean(self):
        from django.core.exceptions import ValidationError

        errors = {}
        if not 1 <= self.season_start <= 12:
            errors["season_start"] = "Le mois doit être compris entre 1 et 12."
        if not 1 <= self.season_end <= 12:
            errors["season_end"] = "Le mois doit être compris entre 1 et 12."
        if self.deposit_percent > 100:
            errors["deposit_percent"] = "L’acompte ne peut pas dépasser 100 %."
        if self.min_quantity <= 0 or self.step_quantity <= 0:
            errors["min_quantity"] = "Les quantités minimales et les pas doivent être positifs."
        if self.pro_price_xof and self.pro_price_xof > self.price_xof:
            errors["pro_price_xof"] = "Le tarif professionnel ne doit pas dépasser le prix public."
        if errors:
            raise ValidationError(errors)


class Lot(models.Model):
    """Passeport de récolte accessible par QR code."""

    product = models.ForeignKey(Product, verbose_name="Produit", on_delete=models.CASCADE, related_name="lots")
    code = models.CharField("Code du lot", max_length=40, unique=True, help_text="Ex. AF-TOM-2612-01. Le QR code pointe vers ce lot.")
    parcel_name = models.CharField("Parcelle", max_length=100)
    harvest_date = models.DateField("Date de récolte")
    packaging_date = models.DateField("Date de conditionnement", null=True, blank=True)
    irrigation = models.CharField("Irrigation", max_length=120, blank=True)
    treatments = models.TextField("Traitements et soins enregistrés", help_text="Décrire factuellement les interventions consignées. Ne rien inventer.")
    quality_checks = models.TextField("Contrôles qualité", blank=True)
    producer = models.CharField("Producteur / responsable", max_length=140, default="Équipe AIN Farm")
    is_published = models.BooleanField("Publié sur le site", default=True)
    created_at = models.DateTimeField("Créé le", auto_now_add=True)
    updated_at = models.DateTimeField("Mis à jour le", auto_now=True)

    class Meta:
        ordering = ["-harvest_date", "code"]
        verbose_name = "Lot tracé"
        verbose_name_plural = "Lots tracés (passeports de récolte)"

    def __str__(self):
        return f"{self.code} — {self.product.name}"

    def get_absolute_url(self):
        return reverse("core:traceability_lot", args=[self.code])
