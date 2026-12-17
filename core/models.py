from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone


class SiteConfig(models.Model):
    """Réglages éditoriaux modifiables depuis l'administration (singleton)."""

    announcement = models.CharField(
        "Bandeau d'annonce",
        max_length=180,
        default="Livraison à Dakar, Thiès et dans les Niayes · Retrait gratuit à la ferme",
    )
    hero_eyebrow = models.CharField("Accroche du hero", max_length=120, default="Ferme maraîchère · Zone des Niayes, Sénégal")
    hero_title = models.CharField("Titre du hero", max_length=90, default="Cultivé avec soin,")
    hero_accent = models.CharField("Titre du hero — accent", max_length=90, default="tracé jusqu’à vous.")
    hero_subtitle = models.TextField(
        "Texte du hero",
        default=(
            "Légumes et fruits frais des Niayes, récoltés à maturité et acheminés rapidement. "
            "Suivez chaque lot de la parcelle jusqu’à votre table."
        ),
    )
    contact_email = models.EmailField("E-mail public", default="bonjour@ainfarm.sn")
    contact_phone = models.CharField("Téléphone public", max_length=40, default="+221 77 000 00 00")
    contact_address = models.CharField(
        "Localisation", max_length=200, default="Zone des Niayes, Sénégal — adresse exacte à confirmer"
    )
    opening_hours = models.CharField("Horaires", max_length=200, default="Lundi – samedi · 8 h à 18 h")
    map_url = models.URLField("Lien carte", default="https://www.google.com/maps/search/?api=1&query=Zone+des+Niayes+S%C3%A9n%C3%A9gal")
    legal_company = models.CharField("Société", max_length=160, default="Atlas Ibrahima Noria Farm (AIN Farm) SARL")
    legal_rc = models.CharField("RCCM", max_length=100, default="À renseigner")
    legal_ninea = models.CharField("NINEA", max_length=100, default="À renseigner")
    legal_capital = models.CharField("Capital social", max_length=100, default="À renseigner")
    legal_director = models.CharField("Responsable de publication", max_length=120, default="La direction d’AIN Farm")
    legal_host = models.CharField("Hébergeur", max_length=180, default="À renseigner avant mise en ligne")
    guide_enabled = models.BooleanField("Afficher le guide AIN Farm", default=True)
    guide_welcome = models.TextField(
        "Message d’accueil du guide",
        default=(
            "Bonjour, moi c’est Awaïdi, votre guide chez AIN Farm. Posez-moi votre question : "
            "je vous réponds à partir des informations de la ferme."
        ),
    )
    guide_fallback = models.TextField(
        "Réponse du guide lorsqu’il ne sait pas",
        blank=True,
        help_text="Laisser vide pour utiliser le message de prudence par défaut. Le guide ne doit jamais inventer une réponse.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Réglages du site"
        verbose_name_plural = "Réglages du site"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Les réglages du site ne peuvent pas être supprimés.")

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "Réglages éditoriaux AIN Farm"


class EditorialPage(models.Model):
    slug = models.SlugField("Adresse de la page", unique=True)
    eyebrow = models.CharField("Sur-titre", max_length=100, blank=True)
    title = models.CharField("Titre", max_length=180)
    intro = models.TextField("Chapeau", blank=True)
    body = models.TextField("Contenu (HTML)", help_text="Contenu de la page. Les titres <h2>, paragraphes <p>, listes <ul> et citations <blockquote> sont mis en forme automatiquement.")
    seo_title = models.CharField("Titre SEO", max_length=70, blank=True)
    seo_description = models.CharField("Description SEO", max_length=170, blank=True)
    is_published = models.BooleanField("Publiée", default=True)
    updated_at = models.DateTimeField("Mise à jour", auto_now=True)

    class Meta:
        ordering = ["title"]
        verbose_name = "Page éditoriale"
        verbose_name_plural = "Pages éditoriales"

    def __str__(self):
        return self.title

class NewsPost(models.Model):
    class Cover(models.TextChoices):
        OLIVE = "olive", "Olive"
        TERRACOTTA = "terracotta", "Terracotta"
        OCHRE = "ochre", "Ocre"
        BROWN = "brown", "Brun"

    slug = models.SlugField("Adresse de l'article", unique=True)
    title = models.CharField("Titre", max_length=180)
    category = models.CharField("Rubrique", max_length=60, default="Journal de la ferme")
    excerpt = models.TextField("Accroche", max_length=300)
    body = models.TextField("Contenu (HTML)")
    cover_style = models.CharField("Ambiance de couverture", max_length=20, choices=Cover.choices, default=Cover.OLIVE)
    cover_image = models.ImageField("Photo de couverture (optionnelle)", upload_to="actualites/", blank=True)
    author = models.CharField("Signature", max_length=80, default="L’équipe AIN Farm")
    published_at = models.DateTimeField("Publié le", default=timezone.now)
    is_published = models.BooleanField("Publié", default=True)

    class Meta:
        ordering = ["-published_at"]
        verbose_name = "Actualité"
        verbose_name_plural = "Actualités"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("core:news_detail", args=[self.slug])


class HarvestAlert(models.Model):
    email = models.EmailField("E-mail")
    product = models.ForeignKey(
        "catalog.Product", verbose_name="Produit", on_delete=models.CASCADE, related_name="alerts", null=True, blank=True
    )
    created_at = models.DateTimeField("Inscrit le", auto_now_add=True)
    notified_at = models.DateTimeField("Alerte envoyée le", null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Alerte récolte"
        verbose_name_plural = "Alertes récoltes"

    def __str__(self):
        return f"{self.email} — {self.product or 'toutes les récoltes'}"


class ContactMessage(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Nouveau"
        READ = "read", "Lu"
        REPLIED = "replied", "Répondu"

    name = models.CharField("Nom", max_length=120)
    email = models.EmailField("E-mail")
    phone = models.CharField("Téléphone", max_length=40, blank=True)
    subject = models.CharField("Objet", max_length=160)
    message = models.TextField("Message")
    status = models.CharField("Statut", max_length=12, choices=Status.choices, default=Status.NEW)
    created_at = models.DateTimeField("Reçu le", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Message de contact"
        verbose_name_plural = "Messages de contact"

    def __str__(self):
        return f"{self.name} — {self.subject}"


class Notification(models.Model):
    class Channel(models.TextChoices):
        EMAIL = "email", "E-mail"
        WHATSAPP = "whatsapp", "WhatsApp"
        SMS = "sms", "SMS"

    class Status(models.TextChoices):
        QUEUED = "queued", "En file"
        SENT = "sent", "Envoyé"
        SIMULATED = "simulated", "Simulé (démo)"
        FAILED = "failed", "Échec"

    kind = models.CharField("Type", max_length=50, default="transactionnel")
    channel = models.CharField("Canal", max_length=12, choices=Channel.choices, default=Channel.EMAIL)
    recipient = models.CharField("Destinataire", max_length=180)
    subject = models.CharField("Objet", max_length=180)
    body = models.TextField("Message")
    reference = models.CharField("Référence", max_length=60, blank=True, db_index=True)
    status = models.CharField("Statut", max_length=12, choices=Status.choices, default=Status.QUEUED)
    error = models.TextField("Erreur", blank=True)
    created_at = models.DateTimeField("Créé le", auto_now_add=True)
    processed_at = models.DateTimeField("Traité le", null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Notification"
        verbose_name_plural = "Notifications (journal des envois)"

    def __str__(self):
        return f"{self.get_channel_display()} → {self.recipient} · {self.status}"


class PageVisit(models.Model):
    """Mesure agrégée et sans identifiant personnel des pages consultées."""

    date = models.DateField("Jour", db_index=True)
    path = models.CharField("Page", max_length=120)
    source = models.CharField("Origine", max_length=80, default="direct")
    count = models.PositiveIntegerField("Vues", default=1)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["date", "path", "source"], name="unique_page_visit_per_day")]
        verbose_name = "Vue agrégée"
        verbose_name_plural = "Vues agrégées (mesure d'audience)"

    def __str__(self):
        return f"{self.date} · {self.path} · {self.source} ({self.count})"
