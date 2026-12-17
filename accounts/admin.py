from django.contrib import admin, messages

from core.notifications import send_notification

from .models import CustomerProfile, ProAccount


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "city", "created_at")
    search_fields = ("user__username", "user__first_name", "user__last_name", "user__email", "phone", "city")


@admin.register(ProAccount)
class ProAccountAdmin(admin.ModelAdmin):
    list_display = ("company_name", "user", "business_type", "phone", "status", "created_at", "reviewed_at")
    list_filter = ("status", "business_type")
    search_fields = ("company_name", "contact_name", "user__email", "phone", "products_needed")
    readonly_fields = ("user", "created_at", "reviewed_at")
    actions = ["approve_accounts", "reject_accounts"]

    @admin.action(description="Valider les comptes professionnels sélectionnés")
    def approve_accounts(self, request, queryset):
        count = 0
        for pro in queryset:
            pro.status = ProAccount.Status.APPROVED
            pro.reviewed_at = pro.updated_at if hasattr(pro, "updated_at") else None
            from django.utils import timezone
            pro.reviewed_at = timezone.now()
            pro.save(update_fields=["status", "reviewed_at"])
            send_notification(
                kind="pro_account_approved", channel="email", recipient=pro.user.email,
                subject="Votre compte professionnel AIN Farm est activé",
                body=(
                    f"Bonjour {pro.contact_name},\n\nVotre compte professionnel pour {pro.company_name} est validé. "
                    "Vous bénéficiez désormais des tarifs professionnels affichés sur la boutique, sous réserve de disponibilité.\n\n"
                    "Pour vos commandes récurrentes, connectez-vous et indiquez votre fréquence au moment du règlement."
                ),
                reference=f"PRO-{pro.pk}",
            )
            count += 1
        self.message_user(request, f"{count} compte(s) professionnel(s) validé(s).", messages.SUCCESS)

    @admin.action(description="Refuser les demandes sélectionnées")
    def reject_accounts(self, request, queryset):
        from django.utils import timezone
        count = queryset.update(status=ProAccount.Status.REJECTED, reviewed_at=timezone.now())
        self.message_user(request, f"{count} demande(s) refusée(s).", messages.WARNING)
