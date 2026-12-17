from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone

from core.models import (
    ContactMessage, EditorialPage, HarvestAlert, NewsPost, Notification, PageVisit, SiteConfig,
)
from core.notifications import send_notification


@admin.register(SiteConfig)
class SiteConfigAdmin(admin.ModelAdmin):
    list_display = ("__str__", "contact_email", "contact_phone", "updated_at")
    readonly_fields = ("updated_at",)

    def changelist_view(self, request, extra_context=None):
        obj = SiteConfig.get_solo()
        return redirect(reverse("admin:core_siteconfig_change", args=[obj.pk]))

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(EditorialPage)
class EditorialPageAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "is_published", "updated_at")
    list_filter = ("is_published",)
    search_fields = ("title", "slug", "intro", "body")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(NewsPost)
class NewsPostAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "author", "published_at", "is_published", "cover_style")
    list_filter = ("is_published", "cover_style", "category")
    search_fields = ("title", "excerpt", "body", "author")
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "published_at"


@admin.register(HarvestAlert)
class HarvestAlertAdmin(admin.ModelAdmin):
    list_display = ("email", "product", "created_at", "notified_at")
    list_filter = ("product", "notified_at")
    search_fields = ("email",)
    readonly_fields = ("created_at", "notified_at")
    actions = ["send_alert"]

    @admin.action(description="Envoyer l’e-mail d’alerte aux abonnés sélectionnés")
    def send_alert(self, request, queryset):
        sent = 0
        for alert in queryset.filter(notified_at__isnull=True):
            product_label = alert.product.name if alert.product else "les prochaines récoltes"
            send_notification(
                kind="harvest_alert", channel="email", recipient=alert.email,
                subject=f"AIN Farm — {product_label} bientôt disponibles",
                body=(
                    f"Bonjour,\n\nBonne nouvelle : {product_label} reviennent bientôt dans la boutique AIN Farm. "
                    "Connectez-vous pour découvrir la récolte du moment et réserver votre part.\n\nL’équipe AIN Farm"
                ),
                reference=f"ALERTE-{alert.pk}",
            )
            alert.notified_at = timezone.now()
            alert.save(update_fields=["notified_at"])
            sent += 1
        self.message_user(request, f"{sent} alerte(s) traitée(s). Consultez le journal des notifications pour le résultat des envois.", messages.SUCCESS)


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "subject", "email", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("name", "email", "phone", "subject", "message")
    list_editable = ("status",)
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("created_at", "kind", "channel", "recipient", "subject", "status", "processed_at")
    list_filter = ("status", "channel", "kind", "created_at")
    search_fields = ("recipient", "subject", "body", "reference")
    readonly_fields = ("kind", "channel", "recipient", "subject", "body", "reference", "status", "error", "processed_at", "created_at")
    date_hierarchy = "created_at"
    actions = ["retry_selected"]

    @admin.action(description="Renvoyer les notifications sélectionnées")
    def retry_selected(self, request, queryset):
        count = 0
        for note in queryset.exclude(channel="email"):
            send_notification(kind=note.kind, channel=note.channel, recipient=note.recipient, subject=note.subject, body=note.body, reference=note.reference)
            count += 1
        for note in queryset.filter(channel="email"):
            send_notification(kind=note.kind, channel="email", recipient=note.recipient, subject=note.subject, body=note.body, reference=note.reference)
            count += 1
        self.message_user(request, f"{count} notification(s) retraitée(s). Consultez la nouvelle ligne du journal.", messages.SUCCESS)

    def has_add_permission(self, request):
        return False


@admin.register(PageVisit)
class PageVisitAdmin(admin.ModelAdmin):
    list_display = ("date", "path", "source", "count")
    list_filter = ("source", "date")
    search_fields = ("path",)
    readonly_fields = ("date", "path", "source", "count")
    date_hierarchy = "date"

    def has_add_permission(self, request):
        return False
