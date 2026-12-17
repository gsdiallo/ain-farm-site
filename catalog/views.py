from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone

from commerce.cart import is_pro_user
from commerce.services import whatsapp_share_url

from .models import Category, Product


def product_list(request):
    products_qs = Product.objects.filter(is_available=True).select_related("category")
    category_slug = request.GET.get("categorie", "").strip()
    query = request.GET.get("q", "").strip()
    availability = request.GET.get("dispo", "").strip()
    season = request.GET.get("saison", "").strip()
    sort = request.GET.get("tri", "featured").strip()

    if category_slug:
        products_qs = products_qs.filter(category__slug=category_slug)
    if query:
        from django.db.models import Q
        products_qs = products_qs.filter(
            Q(name__icontains=query) | Q(tagline__icontains=query) | Q(description__icontains=query) | Q(category__name__icontains=query)
        )
    if availability == "stock":
        products_qs = products_qs.filter(stock_quantity__gt=0, is_preorder=False)
    elif availability == "precommande":
        products_qs = products_qs.filter(is_preorder=True, stock_quantity__gt=0)

    now = timezone.localdate()
    if season == "maintenant":
        month = now.month
    elif season.isdigit() and 1 <= int(season) <= 12:
        month = int(season)
    else:
        month = None
    products = list(products_qs)
    if month is not None:
        products = [p for p in products if month in p.season_months]
    if sort == "price_asc":
        products.sort(key=lambda p: p.price_xof)
    elif sort == "price_desc":
        products.sort(key=lambda p: -p.price_xof)
    elif sort == "name":
        products.sort(key=lambda p: p.name.lower())

    current_category = next((c for c in Category.objects.filter(is_active=True) if c.slug == category_slug), None)
    context = {
        "products": products,
        "categories": Category.objects.filter(is_active=True),
        "current_category": current_category,
        "query": query, "availability": availability, "season": season, "sort": sort,
        "current_month": now.month, "result_count": len(products),
        "months": [
            (1, "Janvier"), (2, "Février"), (3, "Mars"), (4, "Avril"),
            (5, "Mai"), (6, "Juin"), (7, "Juillet"), (8, "Août"),
            (9, "Septembre"), (10, "Octobre"), (11, "Novembre"), (12, "Décembre"),
        ],
        "has_filters": bool(query or category_slug or availability or season or sort != "featured"),
    }
    return render(request, "catalog/product_list.html", context)


def product_detail(request, slug):
    product = get_object_or_404(Product.objects.select_related("category"), slug=slug, is_available=True)
    is_pro = is_pro_user(request.user)
    related = list(Product.objects.filter(category=product.category, is_available=True).exclude(pk=product.pk)[:3])
    if len(related) < 3:
        extra = Product.objects.filter(is_available=True).exclude(pk=product.pk).exclude(pk__in=[p.pk for p in related])[: 3 - len(related)]
        related += list(extra)
    current_lot = product.lots.filter(is_published=True).select_related("product").order_by("-harvest_date").first()
    whatsapp_text = (
        f"Bonjour AIN Farm, je souhaite des informations sur « {product.name} » "
        f"({product.price_for(is_pro):,} FCFA / {product.unit}). ".replace(",", " ")
        + f"Page : {request.build_absolute_uri()}"
    )
    return render(request, "catalog/product_detail.html", {
        "product": product, "related": related, "current_lot": current_lot,
        "is_pro": is_pro, "whatsapp_url": whatsapp_share_url(whatsapp_text),
        "today": timezone.localdate(),
    })
