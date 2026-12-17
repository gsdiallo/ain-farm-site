from datetime import datetime, time, timedelta
from io import BytesIO
from urllib.parse import urlencode

import qrcode
from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.core.paginator import Paginator
from django.db.models import Sum
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST
from django_otp import login as otp_login

from catalog.models import Lot, Product
from commerce.models import Order, QuoteRequest
from commerce.services import acquisition_from_session

from .forms import ContactForm, HarvestAlertForm
from .models import ContactMessage, EditorialPage, HarvestAlert, NewsPost, Notification, PageVisit, SiteConfig
from .notifications import send_notification
from .ratelimit import rate_limited

MONTHS_FR = [
    "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
    "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre",
]


def home(request):
    available_products = list(Product.objects.filter(is_available=True).select_related("category"))
    featured_pool = [p for p in available_products if p.featured]
    poultry_featured = [p for p in featured_pool if p.is_poultry][:2]
    # Une sélection éditoriale mixte : deux produits de la terre, deux de la basse-cour.
    crop_priority = ["tomate-fraiche", "papaye-mure", "aubergine-africaine", "piment-frais"]
    crop_featured = sorted(
        (p for p in featured_pool if not p.is_poultry),
        key=lambda p: crop_priority.index(p.slug) if p.slug in crop_priority else len(crop_priority),
    )[: 4 - len(poultry_featured)]
    products = crop_featured + poultry_featured
    if len(products) < 4:
        for product in featured_pool + available_products:
            if product not in products:
                products.append(product)
            if len(products) == 4:
                break
    poultry_priority = ["oeufs-fermiers", "poulet-fermier-entier", "pintade-fermiere", "cuisses-poulet-fermier"]
    poultry_products = sorted(
        (p for p in available_products if p.is_poultry),
        key=lambda p: poultry_priority.index(p.slug) if p.slug in poultry_priority else len(poultry_priority),
    )[:4]
    preorders = list(Product.objects.filter(is_available=True, is_preorder=True).select_related("category")[:2])
    news = list(NewsPost.objects.filter(is_published=True, published_at__lte=timezone.now())[:3])
    lot = Lot.objects.filter(is_published=True).select_related("product").order_by("-harvest_date").first()
    today = timezone.localdate()
    season_products = [
        p for p in Product.objects.filter(is_available=True).select_related("category")[:24]
        if today.month in p.season_months and p.status_key == "in_stock"
    ][:6]
    month_name = MONTHS_FR[today.month - 1]
    alert_form = HarvestAlertForm()
    return render(request, "core/home.html", {
        "featured_products": products, "poultry_products": poultry_products,
        "preorder_products": preorders, "latest_news": news,
        "season_products": season_products, "today": today, "current_month_name": month_name,
        "demo_lot": lot, "alert_form": alert_form,
    })


def _editorial(request, slug, template_name, extra=None):
    page = get_object_or_404(EditorialPage, slug=slug, is_published=True)
    context = {"page": page}
    if extra:
        context.update(extra)
    return render(request, template_name, context)


def la_ferme(request):
    return _editorial(request, "la-ferme", "core/la_ferme.html")


def qualite(request):
    lot = Lot.objects.filter(is_published=True).select_related("product").order_by("-harvest_date").first()
    return _editorial(request, "qualite-traceabilite", "core/qualite.html", {"demo_lot": lot})


def editorial_page(request, slug):
    page = get_object_or_404(EditorialPage, slug=slug, is_published=True)
    return render(request, "core/page.html", {"page": page})


def news_list(request):
    posts = NewsPost.objects.filter(is_published=True, published_at__lte=timezone.now())
    paginator = Paginator(posts, 6)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "core/news_list.html", {"page_obj": page_obj, "posts": page_obj.object_list})


def news_detail(request, slug):
    post = get_object_or_404(NewsPost, slug=slug, is_published=True)
    if post.published_at > timezone.now() and not request.user.is_staff:
        raise Http404
    related = NewsPost.objects.filter(is_published=True).exclude(pk=post.pk)[:2]
    return render(request, "core/news_detail.html", {"post": post, "related": related})


def traceability_home(request):
    code = (request.GET.get("code") or "").strip()
    if code:
        lot = Lot.objects.filter(code__iexact=code, is_published=True).first()
        if lot:
            return redirect("core:traceability_lot", code=lot.code)
        messages.error(request, f"Aucun passeport de récolte publié ne correspond au code « {code} ». Vérifiez la casse et les tirets.")
    lots = list(Lot.objects.filter(is_published=True).select_related("product")[:6])
    return render(request, "core/traceability_home.html", {"lots": lots, "searched_code": code})


def traceability_lot(request, code):
    lot = get_object_or_404(Lot.objects.select_related("product", "product__category"), code__iexact=code, is_published=True)
    qr_url = reverse("core:traceability_qr", args=[lot.code])
    return render(request, "core/lot.html", {"lot": lot, "qr_url": qr_url})


def traceability_qr(request, code):
    lot = get_object_or_404(Lot, code__iexact=code, is_published=True)
    cache_key = f"qr:{lot.code}:{settings.SITE_URL}"
    png = cache.get(cache_key)
    if not png:
        target = settings.SITE_URL.rstrip("/") + reverse("core:traceability_lot", args=[lot.code])
        qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=3)
        qr.add_data(target)
        qr.make(fit=True)
        image = qr.make_image(fill_color="#2C1E15", back_color="#FBF7F0").convert("RGB")
        buffer = BytesIO()
        image.save(buffer, format="PNG", optimize=True)
        png = buffer.getvalue()
        cache.set(cache_key, png, 60 * 60 * 12)
    response = HttpResponse(png, content_type="image/png")
    response["Cache-Control"] = "public, max-age=3600"
    return response


def calendar(request):
    today = timezone.localdate()
    products = list(Product.objects.filter(is_available=True).select_related("category").order_by("name"))
    months = []
    for number, name in enumerate(MONTHS_FR, start=1):
        months.append({
            "number": number, "name": name, "products": [p for p in products if number in p.season_months],
            "current": number == today.month,
        })
    alert_form = HarvestAlertForm(initial={"product": request.GET.get("produit")} if request.GET.get("produit") else None)
    return render(request, "core/calendar.html", {"months": months, "alert_form": alert_form, "today": today})


def _safe_next(request, default):
    target = request.POST.get("next") or request.GET.get("next")
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return target
    return default


@require_POST
def harvest_alert_subscribe(request):
    if rate_limited(request, "harvest-alert", 8, 1800):
        messages.error(request, "Trop d’inscriptions en peu de temps. Merci de réessayer dans quelques minutes.")
        return redirect(_safe_next(request, reverse("core:calendar")))
    form = HarvestAlertForm(request.POST)
    if form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        product = form.cleaned_data.get("product")
        exists = HarvestAlert.objects.filter(email__iexact=email, product=product).exists()
        if not exists:
            HarvestAlert.objects.create(email=email, product=product)
        label = product.name if product else "les prochaines récoltes"
        messages.success(request, f"Merci ! Votre alerte pour {label} est enregistrée. Nous vous préviendrons dès qu’une récolte est annoncée.")
    else:
        messages.error(request, "Vérifiez votre adresse e-mail pour recevoir l’alerte.")
    return redirect(_safe_next(request, reverse("core:calendar")))


def contact(request):
    if request.method == "POST":
        if rate_limited(request, "contact", 5, 900):
            messages.error(request, "Trop de messages envoyés en peu de temps. Merci de réessayer dans un quart d’heure.")
            return redirect("core:contact")
        form = ContactForm(request.POST)
        if form.is_valid():
            msg = ContactMessage.objects.create(
                name=form.cleaned_data["name"].strip(), email=form.cleaned_data["email"].strip().lower(),
                phone=form.cleaned_data.get("phone", "").strip(), subject=form.cleaned_data["subject"].strip(),
                message=form.cleaned_data["message"].strip(),
            )
            acquisition = acquisition_from_session(request.session)
            send_notification(
                kind="contact_message", channel="email", recipient=settings.COMMERCIAL_EMAIL,
                subject=f"[Contact site] {msg.subject} — {msg.name}",
                body=f"De : {msg.name} <{msg.email}> · {msg.phone or 'téléphone non renseigné'}\nObjet : {msg.subject}\n\n{msg.message}\n\n"
                     f"Origine : {acquisition['source']} / {acquisition['medium'] or '—'}",
                reference=f"MSG-{msg.pk}",
            )
            messages.success(request, "Merci, votre message est bien reçu. Notre équipe vous répond sous 24 heures ouvrées.")
            return redirect("core:contact")
    else:
        form = ContactForm()
    return render(request, "core/contact.html", {"form": form})


def legal_page(request, kind):
    mapping = {"mentions-legales": "mentions-legales", "cgv": "cgv", "confidentialite": "confidentialite"}
    if kind not in mapping:
        raise Http404
    page = get_object_or_404(EditorialPage, slug=mapping[kind], is_published=True)
    return render(request, "core/legal.html", {"page": page, "kind": kind})


def sitemap_page(request):
    products = Product.objects.filter(is_available=True).select_related("category")
    posts = NewsPost.objects.filter(is_published=True)
    return render(request, "core/sitemap_page.html", {"products": products, "posts": posts})


def robots_txt(request):
    body = (
        "User-agent: *\n"
        "Disallow: /admin/\nDisallow: /gestion/\nDisallow: /commander/\nDisallow: /compte/\n"
        "Disallow: /verification-admin/\nDisallow: /api/\n"
        f"Sitemap: {settings.SITE_URL.rstrip('/')}/sitemap.xml\n"
    )
    return HttpResponse(body, content_type="text/plain")


@staff_member_required
def dashboard(request):
    today = timezone.localdate()
    start_date = today - timedelta(days=29)
    start_dt = timezone.make_aware(datetime.combine(start_date, time.min))
    visits = PageVisit.objects.filter(date__gte=start_date).aggregate(total=Sum("count"))["total"] or 0
    quotes_30 = QuoteRequest.objects.filter(created_at__gte=start_dt).count()
    orders_30 = Order.objects.filter(created_at__gte=start_dt).count()
    paid_30 = Order.objects.filter(paid_at__gte=start_dt).aggregate(total=Sum("amount_paid_xof"))["total"] or 0
    leads = quotes_30 + orders_30
    conversion = round((leads / visits) * 100, 1) if visits else 0.0

    chart = []
    for offset in range(13, -1, -1):
        day = today - timedelta(days=offset)
        value = PageVisit.objects.filter(date=day).aggregate(total=Sum("count"))["total"] or 0
        chart.append({"day": day, "value": value})
    chart_max = max([d["value"] for d in chart] + [1])
    for d in chart:
        d["height"] = max(4, round((d["value"] / chart_max) * 100)) if d["value"] else 2

    source_rows = list(
        PageVisit.objects.filter(date__gte=start_date).values("source").annotate(total=Sum("count")).order_by("-total")[:5]
    )
    for row in source_rows:
        row["share"] = round((row["total"] / visits) * 100) if visits else 0

    context = {
        "today": today,
        "visits_30": visits, "quotes_30": quotes_30, "orders_30": orders_30, "paid_30": paid_30,
        "new_leads": leads, "conversion": conversion, "chart": chart, "source_rows": source_rows,
        "quotes_new": QuoteRequest.objects.filter(status="new").count(),
        "quotes_progress": QuoteRequest.objects.filter(status="in_progress").count(),
        "pending_orders": Order.objects.filter(status__in=["pending_payment", "payment_failed"]).count(),
        "to_prepare": Order.objects.filter(status__in=["confirmed", "preparing", "ready"]).count(),
        "deliveries_today": Order.objects.filter(
            delivery_date=today, status__in=["confirmed", "preparing", "ready"]
        ).select_related("zone")[:8],
        "latest_quotes": QuoteRequest.objects.all()[:5],
        "latest_orders": Order.objects.all()[:6],
        "low_stock": Product.objects.filter(is_available=True, stock_quantity__lte=5).select_related("category"),
        "failed_notifications": Notification.objects.filter(status="failed").order_by("-created_at")[:3],
        "recent_notifications": Notification.objects.all()[:4],
    }
    return render(request, "core/dashboard.html", context)


@login_required
def admin_otp(request):
    if not request.user.is_staff:
        raise Http404
    next_url = _safe_next(request, reverse("core:dashboard"))
    if request.user.is_verified():
        return redirect(next_url)
    devices = list(request.user.totpdevice_set.filter(confirmed=True))
    if request.method == "POST":
        code = (request.POST.get("code") or "").strip().replace(" ", "")
        if rate_limited(request, "admin-otp", 6, 300):
            messages.error(request, "Trop de tentatives. Patientez cinq minutes avant de réessayer.")
        elif not code.isdigit() or len(code) != 6:
            messages.error(request, "Saisissez le code à 6 chiffres de votre application d’authentification.")
        else:
            for device in devices:
                if device.verify_token(code):
                    otp_login(request, device)
                    messages.success(request, "Double authentification validée. Bienvenue dans l’espace de gestion.")
                    return redirect(next_url)
            messages.error(request, "Code invalide ou expiré. Vérifiez l’heure de votre téléphone puis réessayez.")
    return render(request, "core/admin_otp.html", {"devices": devices, "next": next_url})


@require_GET
def health(request):
    try:
        Product.objects.exists()
        db_ok = True
    except Exception:
        db_ok = False
    status = 200 if db_ok else 503
    return JsonResponse({"status": "ok" if db_ok else "degraded", "database": db_ok, "mode": "demo" if settings.DEMO_MODE else "production", "time": timezone.now().isoformat()}, status=status)
