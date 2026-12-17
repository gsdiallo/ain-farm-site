from django.conf import settings
from django.utils import timezone

from .models import SiteConfig


def site_context(request):
    try:
        site = SiteConfig.get_solo()
    except Exception:  # base non migrée : les pages d'erreur doivent rester rendables
        site = SiteConfig()
    cart = request.session.get("cart", {}) if hasattr(request, "session") else {}
    guide_suggestions = []
    if getattr(site, "guide_enabled", False):
        try:
            from guide.engine import public_suggestions

            guide_suggestions = public_suggestions()
        except Exception:  # nouvelle app non migrée : ne jamais casser la page
            guide_suggestions = []
    return {
        "site": site,
        "guide_suggestions": guide_suggestions,
        "demo_mode": settings.DEMO_MODE,
        "demo_banner": settings.DEMO_BANNER,
        "public_whatsapp_number": settings.WHATSAPP_NUMBER,
        "cart_count": len(cart),
        "current_year": timezone.localdate().year,
        "site_url": settings.SITE_URL,
    }
