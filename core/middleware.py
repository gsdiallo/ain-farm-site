from urllib.parse import urlparse

from django.db.models import F
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.utils import timezone

from .models import PageVisit

EXCLUDED_PREFIXES = (
    "/static/", "/media/", "/admin/", "/gestion/", "/verification-admin/", "/api/",
    "/sante/", "/favicon", "/robots.txt", "/sitemap.xml",
)
TRACKED_PREFIXES = ("/", "/produits/", "/la-ferme/", "/qualite-traceabilite/", "/actualites/",
                    "/tracabilite/", "/calendrier/", "/contact/", "/professionnels/", "/devis-commande/")


class AdminOTPRequiredMiddleware:
    """Après le mot de passe, exige un code TOTP pour tout accès à l'administration."""

    ALLOWED_PATHS = ("/verification-admin/", "/admin/logout/", "/admin/password_change/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        protected = request.path.startswith("/admin/") or request.path.startswith("/gestion/")
        if protected and user is not None and user.is_authenticated and user.is_staff:
            if not user.is_verified():
                if request.path not in self.ALLOWED_PATHS:
                    verify_url = reverse("core:admin_otp")
                    return HttpResponseRedirect(f"{verify_url}?next={request.path}")
        return self.get_response(request)


class AcquisitionMiddleware:
    """Mémorise l'origine (UTM / référent) et agrège les vues, sans identifiant visiteur."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if hasattr(request, "session") and not request.session.get("acquisition"):
            if request.GET.get("utm_source"):
                request.session["acquisition"] = {
                    "source": request.GET.get("utm_source", "")[:80],
                    "medium": request.GET.get("utm_medium", "")[:80],
                    "campaign": request.GET.get("utm_campaign", "")[:120],
                    "referrer": request.GET.get("utm_referrer", "")[:250],
                }
            else:
                referrer = request.META.get("HTTP_REFERER", "")
                host = urlparse(referrer).hostname or ""
                own_host = request.get_host().split(":")[0]
                if referrer and host and host != own_host:
                    request.session["acquisition"] = {
                        "source": "référent",
                        "medium": host[:80],
                        "campaign": "",
                        "referrer": referrer[:250],
                    }
                elif request.path == "/" and not request.GET:
                    request.session["acquisition"] = {"source": "direct", "medium": "", "campaign": "", "referrer": ""}
        response = self.get_response(request)
        self._track_visit(request, response)
        return response

    def _track_visit(self, request, response):
        try:
            if request.method != "GET" or response.status_code != 200:
                return
            if getattr(response, "streaming", False) or "text/html" not in response.get("Content-Type", ""):
                return
            if request.headers.get("x-requested-with") == "XMLHttpRequest":
                return
            if request.path.startswith(EXCLUDED_PREFIXES):
                return
            user = getattr(request, "user", None)
            if user is not None and user.is_authenticated and user.is_staff:
                return
            source = (request.session.get("acquisition") or {}).get("source") or "direct"
            clean_path = request.path[:120]
            today = timezone.localdate()
            visit, created = PageVisit.objects.get_or_create(
                date=today, path=clean_path, source=source, defaults={"count": 1}
            )
            if not created:
                PageVisit.objects.filter(pk=visit.pk).update(count=F("count") + 1)
        except Exception:
            # La mesure d'audience ne doit jamais empêcher l'affichage du site.
            pass
