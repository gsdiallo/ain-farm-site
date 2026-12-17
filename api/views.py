import hmac

from django.conf import settings
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

from catalog.models import Product


def _json_error(message, status):
    return JsonResponse({"detail": message}, status=status)


@require_GET
def stock_feed(request):
    """Flux de disponibilités pour l'ERP : lecture seule, jeton partagé, aucune donnée client."""
    expected = getattr(settings, "ERP_API_TOKEN", "")
    if not expected:
        return _json_error("Flux non configuré. Définissez ERP_API_TOKEN.", 503)
    provided = ""
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        provided = auth[7:].strip()
    if not provided:
        provided = request.headers.get("X-AIN-Secret", "").strip()
    if not hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8")):
        return _json_error("Jeton absent ou invalide.", 401)
    products = Product.objects.filter(is_available=True).order_by("category__order", "name")
    rows = []
    for product in products:
        rows.append({
            "sku": product.slug,
            "name": product.name,
            "category": product.category.slug,
            "unit": product.unit,
            "stock_quantity": str(product.stock_quantity),
            "available_for_order": product.can_order,
            "in_season": product.is_in_season,
            "preorder": product.is_preorder,
            "expected_harvest_date": product.expected_harvest_date.isoformat() if product.expected_harvest_date else None,
            "updated_at": product.updated_at.isoformat() if product.updated_at else None,
        })
    return JsonResponse({
        "generated_at": timezone.now().isoformat(),
        "currency": "XOF",
        "source": "ain-farm-site",
        "read_only": True,
        "products": rows,
    }, json_dumps_params={"ensure_ascii": False})
