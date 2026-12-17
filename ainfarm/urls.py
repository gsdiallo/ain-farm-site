from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from core.sitemaps import LotSitemap, NewsSitemap, ProductSitemap, StaticViewSitemap

admin.site.site_header = "AIN Farm — Administration"
admin.site.site_title = "AIN Farm"
admin.site.index_title = "Pilotage du site"

sitemaps = {
    "pages": StaticViewSitemap,
    "produits": ProductSitemap,
    "actualites": NewsSitemap,
    "lots": LotSitemap,
}

# L'ERP est un chantier séparé, monté sous /erp/ lorsqu'il est importable.
# Le site vitrine et la boutique ne doivent jamais dépendre de sa disponibilité.
try:
    erp_urlpatterns = [path("erp/", include("erp.urls"))] if getattr(settings, "ENABLE_ERP", False) else []
except (ImportError, AttributeError):
    erp_urlpatterns = []

urlpatterns = [
    path("admin/", admin.site.urls),
    path("compte/", include("accounts.urls")),
    *erp_urlpatterns,
    path("produits/", include("catalog.urls")),
    path("api/", include("api.urls")),
    path("", include("guide.urls")),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="sitemap"),
    path("", include("commerce.urls")),
    path("", include("core.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler404 = "core.error_views.page_not_found"
handler500 = "core.error_views.server_error"
