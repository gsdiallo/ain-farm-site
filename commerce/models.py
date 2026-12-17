import secrets
import uuid

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


def generate_reference(prefix):
    date_part = timezone.localdate().strftime("%Y%m%d")
    model = Order if prefix == "AF" else QuoteRequest
    for _ in range(20):
        candidate = f"{prefix}-{date_part}-{secrets.token_hex(3).upper()}"
        if not model.objects.filter(ref=candidate).exists():
            return candidate
    return f"{prefix}-{date_part}-{uuid.uuid4().hex[:10].upper()}"


class DeliveryZone(models.Model):
    name = models.CharField("Zone", max_length=100, unique=True)
    slug = models.SlugField("Identifiant", unique=True)
    fee_xof = models.PositiveIntegerField("Frais de livraison (FCFA)")
    lead_time = models.CharField("Délai indicatif", max_length=80, default="24 à 48 h ouvrées")
    description = models.CharField("Précisions", max_length=220, blank=True)
    is_active = models.BooleanField("Zone active", default=True)
    sort_order = models.PositiveSmallIntegerField("Ordre", default=0)

    class Meta:
        ordering = ["sort_order", "fee_xof"]
        verbose_name = "Zone de livraison"
        verbose_name_plural = "Zones de livraison"

    def __str__(self):
        return f"{self.name} — {self.fee_xof:,} FCFA".replace(",", " ")


class Order(models.Model):
    class Fulfillment(models.TextChoices):
        DELIVERY = "delivery", "Livraison"
        PICKUP = "pickup", "Retrait à la ferme"

    class Slot(models.TextChoices):
        MORNING = "morning", "Matin (8 h – 12 h)"
        AFTERNOON = "afternoon", "Après-midi (14 h – 18 h)"

    class PaymentMethod(models.TextChoices):
        WAVE = "wave", "Wave"
        ORANGE = "orange_money", "Orange Money"
        CARD = "card", "Carte bancaire"
        COD = "cod", "Paiement à la livraison"

    class PaymentStatus(models.TextChoices):
        PENDING = "pending", "En attente de paiement"
        PAID = "paid", "Payé"
        DEPOSIT_PAID = "deposit_paid", "Acompte réglé"
        FAILED = "failed", "Paiement refusé"
        COD_DUE = "cod_due", "À payer à la livraison"
        REFUNDED = "refunded", "Remboursé"

    class Status(models.TextChoices):
        PENDING_PAYMENT = "pending_payment", "En attente de paiement"
        PAYMENT_FAILED = "payment_failed", "Paiement à reprendre"
        CONFIRMED = "confirmed", "Confirmée"
        PREPARING = "preparing", "En préparation"
        READY = "ready", "Prête"
        DELIVERED = "delivered", "Livrée"
        CANCELLED = "cancelled", "Annulée"

    ref = models.CharField("Référence", max_length=32, unique=True, editable=False)
    access_token = models.UUIDField("Jeton de suivi", default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="Compte client", on_delete=models.SET_NULL, null=True, blank=True, related_name="orders")
    first_name = models.CharField("Prénom", max_length=80)
    last_name = models.CharField("Nom", max_length=80)
    email = models.EmailField("E-mail")
    phone = models.CharField("Téléphone", max_length=40)
    company_name = models.CharField("Structure (optionnel)", max_length=150, blank=True)
    fulfillment = models.CharField("Mode de réception", max_length=12, choices=Fulfillment.choices, default=Fulfillment.DELIVERY)
    zone = models.ForeignKey(DeliveryZone, verbose_name="Zone", on_delete=models.PROTECT, null=True, blank=True)
    address = models.CharField("Adresse", max_length=220, blank=True)
    city = models.CharField("Ville / quartier", max_length=100, blank=True)
    instructions = models.CharField("Instructions de livraison", max_length=300, blank=True)
    delivery_date = models.DateField("Date souhaitée")
    delivery_slot = models.CharField("Créneau", max_length=12, choices=Slot.choices, default=Slot.MORNING)
    payment_method = models.CharField("Moyen de paiement", max_length=20, choices=PaymentMethod.choices)
    payment_status = models.CharField("Statut du paiement", max_length=12, choices=PaymentStatus.choices, default=PaymentStatus.PENDING)
    status = models.CharField("Statut de la commande", max_length=20, choices=Status.choices, default=Status.PENDING_PAYMENT)
    subtotal_xof = models.PositiveIntegerField("Sous-total (FCFA)", default=0)
    delivery_fee_xof = models.PositiveIntegerField("Livraison (FCFA)", default=0)
    total_xof = models.PositiveIntegerField("Total (FCFA)", default=0)
    amount_due_now_xof = models.PositiveIntegerField("Montant à régler aujourd’hui (FCFA)", default=0)
    amount_paid_xof = models.PositiveIntegerField("Montant encaissé (FCFA)", default=0)
    has_preorder = models.BooleanField("Contient une précommande", default=False)
    is_pro = models.BooleanField("Tarif professionnel appliqué", default=False)
    wants_recurring = models.BooleanField("Souhaite une commande récurrente", default=False)
    recurrence_frequency = models.CharField("Fréquence souhaitée", max_length=20, blank=True)
    notify_whatsapp = models.BooleanField("Notifications WhatsApp demandées", default=False)
    stock_reserved = models.BooleanField("Stock réservé", default=True)
    stock_released_at = models.DateTimeField("Stock libéré le", null=True, blank=True)
    invoice_number = models.CharField("Numéro de facture", max_length=30, blank=True)
    invoice_issued_at = models.DateTimeField("Facture émise le", null=True, blank=True)
    paid_at = models.DateTimeField("Encaissé le", null=True, blank=True)
    source = models.CharField("Origine", max_length=80, blank=True)
    medium = models.CharField("Support d’acquisition", max_length=80, blank=True)
    campaign = models.CharField("Campagne", max_length=120, blank=True)
    referrer = models.CharField("Référent", max_length=250, blank=True)
    created_at = models.DateTimeField("Créée le", auto_now_add=True)
    updated_at = models.DateTimeField("Mise à jour le", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Commande"
        verbose_name_plural = "Commandes"

    def save(self, *args, **kwargs):
        if not self.ref:
            self.ref = generate_reference("AF")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ref} — {self.first_name} {self.last_name}"

    def get_absolute_url(self):
        return reverse("commerce:confirmation", args=[self.ref])

    @property
    def balance_due_xof(self):
        return max(0, self.total_xof - self.amount_due_now_xof)

    @property
    def amount_outstanding_xof(self):
        return max(0, self.total_xof - self.amount_paid_xof)

    @property
    def can_have_invoice(self):
        return self.invoice_number != "" and self.status in {
            self.Status.CONFIRMED, self.Status.PREPARING, self.Status.READY, self.Status.DELIVERED
        }

    @property
    def is_paid(self):
        return self.payment_status == self.PaymentStatus.PAID

    @property
    def is_confirmed(self):
        return self.status in {self.Status.CONFIRMED, self.Status.PREPARING, self.Status.READY, self.Status.DELIVERED}

    @property
    def payment_hint(self):
        if self.payment_method == self.PaymentMethod.COD:
            return "Règlement à la remise de la commande."
        if self.payment_status == self.PaymentStatus.DEPOSIT_PAID:
            return "Acompte de précommande réglé en ligne ; solde à la livraison."
        if self.has_preorder:
            return "Précommande : un acompte est demandé à la commande."
        return "Commande réglée en ligne."


class OrderItem(models.Model):
    order = models.ForeignKey(Order, verbose_name="Commande", on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("catalog.Product", verbose_name="Produit", on_delete=models.PROTECT, related_name="order_items")
    name = models.CharField("Désignation", max_length=140)
    unit = models.CharField("Unité", max_length=30)
    unit_price_xof = models.PositiveIntegerField("Prix unitaire (FCFA)")
    quantity = models.DecimalField("Quantité", max_digits=10, decimal_places=2)
    line_total_xof = models.PositiveIntegerField("Montant (FCFA)")
    is_preorder = models.BooleanField("Précommande", default=False)
    deposit_percent = models.PositiveSmallIntegerField("Acompte (%)", default=0)
    expected_harvest_date = models.DateField("Récolte prévue le", null=True, blank=True)

    class Meta:
        ordering = ["pk"]
        verbose_name = "Ligne de commande"
        verbose_name_plural = "Lignes de commande"

    def __str__(self):
        return f"{self.name} × {self.quantity} {self.unit}"

    @property
    def quantity_display(self):
        value = self.quantity
        if value == value.to_integral_value():
            return str(int(value))
        return f"{value.normalize():f}".replace(".", ",")


class StockMovement(models.Model):
    class Reason(models.TextChoices):
        ORDER = "order", "Réservation commande"
        RELEASE = "release", "Libération réservation"
        ADJUSTMENT = "adjustment", "Ajustement manuel"
        RESTOCK = "restock", "Entrée / récolte"

    product = models.ForeignKey("catalog.Product", verbose_name="Produit", on_delete=models.PROTECT, related_name="stock_movements")
    delta = models.DecimalField("Variation", max_digits=10, decimal_places=2)
    reason = models.CharField("Motif", max_length=20, choices=Reason.choices)
    reference = models.CharField("Référence", max_length=60, blank=True)
    note = models.CharField("Note", max_length=220, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField("Le", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Mouvement de stock"
        verbose_name_plural = "Mouvements de stock"

    def __str__(self):
        sign = "+" if self.delta > 0 else ""
        return f"{self.product.name} · {sign}{self.delta} · {self.get_reason_display()}"


class PaymentTransaction(models.Model):
    class Status(models.TextChoices):
        INITIATED = "initiated", "Initiée"
        SUCCEEDED = "succeeded", "Réussie"
        FAILED = "failed", "Échouée"
        CANCELLED = "cancelled", "Annulée"

    order = models.ForeignKey(Order, verbose_name="Commande", on_delete=models.CASCADE, related_name="transactions")
    provider = models.CharField("Prestataire", max_length=30)
    reference = models.CharField("Référence transaction", max_length=60, unique=True)
    amount_xof = models.PositiveIntegerField("Montant (FCFA)")
    status = models.CharField("Statut", max_length=12, choices=Status.choices, default=Status.INITIATED)
    payload = models.JSONField("Journal technique", default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Transaction de paiement"
        verbose_name_plural = "Transactions de paiement"

    def __str__(self):
        return f"{self.provider} · {self.reference} · {self.status}"

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = f"TX-{secrets.token_hex(6).upper()}"
        super().save(*args, **kwargs)


class QuoteRequest(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Nouvelle"
        IN_PROGRESS = "in_progress", "En traitement"
        ACCEPTED = "accepted", "Acceptée"
        REFUSED = "refused", "Refusée"

    class BuyerType(models.TextChoices):
        INDIVIDUAL = "individual", "Particulier"
        HORECA = "horeca", "Restaurant, hôtel ou cantine"
        WHOLESALER = "wholesaler", "Grossiste ou revendeur"
        PARTNER = "partner", "Partenaire ou financeur"

    class RequestType(models.TextChoices):
        QUOTE = "quote", "Demande de devis"
        ORDER = "order", "Demande de commande"

    class ErpStatus(models.TextChoices):
        NOT_CONFIGURED = "not_configured", "ERP non connecté"
        PENDING = "pending", "À transmettre"
        SYNCED = "synced", "Transmise"
        FAILED = "failed", "Échec de transmission"

    ref = models.CharField("Référence", max_length=32, unique=True, editable=False)
    access_token = models.UUIDField("Jeton de suivi", default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="quote_requests")
    name = models.CharField("Nom et prénom", max_length=120)
    email = models.EmailField("E-mail")
    phone = models.CharField("Téléphone", max_length=40)
    organization = models.CharField("Structure (optionnel)", max_length=150, blank=True)
    buyer_type = models.CharField("Profil", max_length=16, choices=BuyerType.choices, default=BuyerType.INDIVIDUAL)
    request_type = models.CharField("Nature de la demande", max_length=10, choices=RequestType.choices, default=RequestType.QUOTE)
    delivery_location = models.CharField("Lieu de livraison / retrait", max_length=180)
    desired_date = models.DateField("Date souhaitée", null=True, blank=True)
    message = models.TextField("Précisions", blank=True)
    status = models.CharField("Suivi commercial", max_length=14, choices=Status.choices, default=Status.NEW)
    source = models.CharField("Origine", max_length=80, blank=True)
    medium = models.CharField("Support d’acquisition", max_length=80, blank=True)
    campaign = models.CharField("Campagne", max_length=120, blank=True)
    referrer = models.CharField("Référent", max_length=250, blank=True)
    erp_status = models.CharField("Transmission ERP", max_length=18, choices=ErpStatus.choices, default=ErpStatus.NOT_CONFIGURED)
    erp_reference = models.CharField("Référence ERP", max_length=80, blank=True)
    erp_error = models.TextField("Dernière erreur ERP", blank=True)
    erp_synced_at = models.DateTimeField("Transmise à l’ERP le", null=True, blank=True)
    created_at = models.DateTimeField("Reçue le", auto_now_add=True)
    updated_at = models.DateTimeField("Mise à jour le", auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Demande de devis / commande"
        verbose_name_plural = "Demandes de devis et commandes"

    def save(self, *args, **kwargs):
        if not self.ref:
            self.ref = generate_reference("DEV")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ref} — {self.name} ({self.get_status_display()})"

    @property
    def status_class(self):
        return {"new": "info", "in_progress": "warning", "accepted": "success", "refused": "danger"}.get(self.status, "info")


class QuoteItem(models.Model):
    quote = models.ForeignKey(QuoteRequest, verbose_name="Demande", on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("catalog.Product", verbose_name="Produit", on_delete=models.SET_NULL, null=True, blank=True)
    product_name = models.CharField("Produit demandé", max_length=140)
    unit = models.CharField("Unité", max_length=30, blank=True)
    quantity = models.DecimalField("Quantité", max_digits=10, decimal_places=2)
    note = models.CharField("Précision", max_length=180, blank=True)

    class Meta:
        ordering = ["pk"]
        verbose_name = "Ligne de demande"
        verbose_name_plural = "Lignes de demande"

    def __str__(self):
        return f"{self.product_name} × {self.quantity}"
