from django.contrib import admin, messages

from . import services
from .erp import is_configured, transmit_quote
from .models import (
    DeliveryZone, Order, OrderItem, PaymentTransaction, QuoteItem, QuoteRequest, StockMovement,
)


@admin.register(DeliveryZone)
class DeliveryZoneAdmin(admin.ModelAdmin):
    list_display = ("name", "fee_xof", "lead_time", "is_active", "sort_order")
    list_editable = ("fee_xof", "lead_time", "is_active", "sort_order")
    prepopulated_fields = {"slug": ("name",)}


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    can_delete = False
    readonly_fields = ("product", "name", "unit", "unit_price_xof", "quantity", "line_total_xof", "is_preorder", "deposit_percent", "expected_harvest_date")
    fields = readonly_fields

    def has_add_permission(self, request, obj=None):
        return False


class PaymentTransactionInline(admin.TabularInline):
    model = PaymentTransaction
    extra = 0
    can_delete = False
    readonly_fields = ("provider", "reference", "amount_xof", "status", "payload", "created_at", "updated_at")
    fields = readonly_fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("ref", "customer", "total_xof", "payment_method", "payment_status", "status", "delivery_date", "created_at")
    list_filter = ("status", "payment_status", "payment_method", "fulfillment", "is_pro", "has_preorder", "zone")
    search_fields = ("ref", "first_name", "last_name", "email", "phone", "company_name")
    date_hierarchy = "created_at"
    readonly_fields = (
        "ref", "access_token", "subtotal_xof", "delivery_fee_xof", "total_xof", "amount_due_now_xof",
        "amount_paid_xof", "invoice_number", "invoice_issued_at", "paid_at", "stock_reserved",
        "stock_released_at", "is_pro", "has_preorder", "created_at", "updated_at",
        "source", "medium", "campaign", "referrer",
    )
    fieldsets = (
        ("Référence & statut", {"fields": ("ref", "status", "payment_status", "payment_method", "created_at", "updated_at")}),
        ("Client", {"fields": ("user", "first_name", "last_name", "email", "phone", "company_name", "notify_whatsapp")}),
        ("Réception", {"fields": ("fulfillment", "zone", "address", "city", "instructions", "delivery_date", "delivery_slot")}),
        ("Montants", {"fields": ("subtotal_xof", "delivery_fee_xof", "total_xof", "amount_due_now_xof", "amount_paid_xof", "is_pro", "has_preorder")}),
        ("Engagements & facture", {"fields": ("wants_recurring", "recurrence_frequency", "stock_reserved", "stock_released_at", "invoice_number", "invoice_issued_at", "paid_at")}),
        ("Acquisition & suivi", {"fields": ("source", "medium", "campaign", "referrer", "access_token")}),
    )
    inlines = [OrderItemInline, PaymentTransactionInline]
    actions = ["action_preparing", "action_ready", "action_delivered", "action_collect_cod"]

    @admin.display(description="Client")
    def customer(self, obj):
        return f"{obj.first_name} {obj.last_name}"

    def _transition(self, request, queryset, from_states, to_state, label):
        count = 0
        for order in queryset:
            if order.status in from_states:
                order.status = to_state
                order.save(update_fields=["status", "updated_at"])
                count += 1
        self.message_user(request, f"{count} commande(s) passée(s) en « {label} ».", messages.SUCCESS)

    @admin.action(description="Marquer en préparation")
    def action_preparing(self, request, queryset):
        self._transition(request, queryset, {"confirmed"}, "preparing", "En préparation")

    @admin.action(description="Marquer prête")
    def action_ready(self, request, queryset):
        self._transition(request, queryset, {"confirmed", "preparing"}, "ready", "Prête")

    @admin.action(description="Marquer livrée / retirée")
    def action_delivered(self, request, queryset):
        self._transition(request, queryset, {"ready"}, "delivered", "Livrée")

    @admin.action(description="Encaisser le paiement à la livraison (COD)")
    def action_collect_cod(self, request, queryset):
        done, failed = 0, 0
        for order in queryset:
            try:
                services.collect_cod_payment(order)
                done += 1
            except Exception as exc:
                failed += 1
                self.message_user(request, f"{order.ref} : {exc}", messages.ERROR)
        if done:
            self.message_user(request, f"{done} encaissement(s) COD enregistré(s).", messages.SUCCESS)

    def has_delete_permission(self, request, obj=None):
        return False


class QuoteItemInline(admin.TabularInline):
    model = QuoteItem
    extra = 0
    fields = ("product", "product_name", "unit", "quantity", "note")


@admin.register(QuoteRequest)
class QuoteRequestAdmin(admin.ModelAdmin):
    list_display = ("ref", "name", "organization", "buyer_type", "request_type", "status", "erp_status", "created_at")
    list_filter = ("status", "buyer_type", "request_type", "erp_status", "created_at")
    search_fields = ("ref", "name", "email", "phone", "organization", "message")
    date_hierarchy = "created_at"
    readonly_fields = (
        "ref", "access_token", "user", "source", "medium", "campaign", "referrer",
        "erp_status", "erp_reference", "erp_error", "erp_synced_at", "created_at", "updated_at",
    )
    fieldsets = (
        ("Demande", {"fields": ("ref", "request_type", "status", "created_at", "updated_at")}),
        ("Contact", {"fields": ("name", "email", "phone", "organization", "buyer_type", "user")}),
        ("Besoin", {"fields": ("delivery_location", "desired_date", "message")}),
        ("Acquisition", {"fields": ("source", "medium", "campaign", "referrer", "access_token")}),
        ("Transmission ERP", {"fields": ("erp_status", "erp_reference", "erp_error", "erp_synced_at")}),
    )
    inlines = [QuoteItemInline]
    actions = ["mark_in_progress", "mark_accepted", "mark_refused", "retry_erp"]

    @admin.action(description="Prendre en charge (en traitement)")
    def mark_in_progress(self, request, queryset):
        queryset.update(status=QuoteRequest.Status.IN_PROGRESS)

    @admin.action(description="Marquer acceptée")
    def mark_accepted(self, request, queryset):
        queryset.update(status=QuoteRequest.Status.ACCEPTED)

    @admin.action(description="Marquer refusée")
    def mark_refused(self, request, queryset):
        queryset.update(status=QuoteRequest.Status.REFUSED)

    @admin.action(description="Retransmettre à l’ERP")
    def retry_erp(self, request, queryset):
        if not is_configured():
            self.message_user(request, "ERP non configuré : renseignez ERP_BASE_URL et ERP_SECRET.", messages.WARNING)
            return
        ok, ko = 0, 0
        for quote in queryset:
            transmit_quote(quote)
            if quote.erp_status == QuoteRequest.ErpStatus.SYNCED:
                ok += 1
            else:
                ko += 1
        self.message_user(request, f"Transmission : {ok} réussie(s), {ko} en échec.", messages.SUCCESS if not ko else messages.WARNING)


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("created_at", "product", "delta", "reason", "reference", "created_by")
    list_filter = ("reason", "created_at")
    search_fields = ("product__name", "reference", "note")
    readonly_fields = ("product", "delta", "reason", "reference", "note", "created_by", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ("reference", "order", "provider", "amount_xof", "status", "created_at")
    list_filter = ("status", "provider", "created_at")
    search_fields = ("reference", "order__ref")
    readonly_fields = ("order", "provider", "reference", "amount_xof", "status", "payload", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False
