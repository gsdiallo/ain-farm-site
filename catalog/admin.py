from django.contrib import admin, messages
from django.utils.html import format_html

from .models import Category, Lot, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "order", "is_active", "product_count")
    list_editable = ("order", "is_active")
    prepopulated_fields = {"slug": ("name",)}
    list_filter = ("is_active",)

    @admin.display(description="Produits")
    def product_count(self, obj):
        return obj.products.count()


class LotInline(admin.TabularInline):
    model = Lot
    extra = 0
    fields = ("code", "parcel_name", "harvest_date", "packaging_date", "irrigation", "quality_checks", "is_published")
    show_change_link = True


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price_xof", "pro_price_xof", "stock_quantity", "is_preorder", "is_available", "featured", "status_badge")
    list_editable = ("price_xof", "pro_price_xof", "is_preorder", "is_available", "featured")
    list_filter = ("is_available", "is_preorder", "category", "featured")
    search_fields = ("name", "tagline", "description")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("stock_quantity", "season_preview", "created_at", "updated_at")
    inlines = [LotInline]
    fieldsets = (
        ("Identité", {"fields": ("category", "name", "slug", "tagline", "description", "illustration", "image")}),
        ("Prix & unité", {"fields": ("unit", "price_xof", "pro_price_xof", "deposit_percent")}),
        ("Stock & commande", {"fields": ("stock_quantity", "min_quantity", "step_quantity", "is_available", "is_preorder", "expected_harvest_date")}),
        ("Saisonnalité & mise en avant", {"fields": ("season_start", "season_end", "season_label", "season_preview", "featured", "conservation")}),
        ("Horodatage", {"fields": ("created_at", "updated_at")}),
    )

    @admin.display(description="Disponibilité", boolean=True)
    def status_badge(self, obj):
        return obj.can_order

    @admin.display(description="Mois de présence")
    def season_preview(self, obj):
        return ", ".join(obj.season_months) if obj.season_months else "—"

    def save_model(self, request, obj, form, change):
        if change:
            previous = Product.objects.get(pk=obj.pk)
            delta = obj.stock_quantity - previous.stock_quantity
            super().save_model(request, obj, form, change)
            if delta:
                from commerce.models import StockMovement
                StockMovement.objects.create(product=obj, delta=delta, reason=StockMovement.Reason.ADJUSTMENT, note="Ajustement depuis l’administration", created_by=request.user)
        else:
            super().save_model(request, obj, form, change)


@admin.register(Lot)
class LotAdmin(admin.ModelAdmin):
    list_display = ("code", "product", "harvest_date", "parcel_name", "is_published", "passport_link")
    list_filter = ("is_published", "product__category", "irrigation")
    search_fields = ("code", "product__name", "parcel_name")
    list_editable = ("is_published",)
    date_hierarchy = "harvest_date"

    @admin.display(description="Passeport")
    def passport_link(self, obj):
        if not obj.pk:
            return "—"
        return format_html('<a href="/tracabilite/{}/" target="_blank">Ouvrir ↗</a>', obj.code)
