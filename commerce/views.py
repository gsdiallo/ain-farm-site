from datetime import date, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from catalog.models import Product
from core.ratelimit import rate_limited
from core.templatetags.ainfarm import fcf

from . import services
from .cart import (
    CartError, add_to_cart, clear_cart, get_cart, remove_from_cart, update_cart_item,
)
from .erp import is_configured, transmit_quote
from .forms import (
    CheckoutContactForm, CheckoutDeliveryForm, PaymentForm, QuoteItemFormSet, QuoteRequestForm,
)
from .invoices import invoice_pdf_response
from .models import DeliveryZone, Order, PaymentTransaction, QuoteItem, QuoteRequest
from .services import (
    CheckoutError, PaymentError, acquisition_from_session, cancel_pending_order,
    create_order_from_cart, mark_transaction_failed, mark_transaction_success,
    queue_order_notifications, queue_payment_confirmed, queue_quote_notifications,
    retry_payment, whatsapp_share_url,
)

CHECKOUT_DELIVERY = "checkout_delivery"
CHECKOUT_CONTACT = "checkout_contact"


def _safe_next(request, fallback):
    target = request.POST.get("next") or request.GET.get("next")
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return target
    return fallback


# ---------------------------------------------------------------------------
# Panier
# ---------------------------------------------------------------------------
def cart_detail(request):
    cart = get_cart(request)
    return render(request, "commerce/cart.html", {"cart": cart})


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_available=True)
    quantity = request.POST.get("quantity") or None
    try:
        add_to_cart(request, product, quantity)
        messages.success(request, f"{product.name} a été ajouté à votre panier.")
    except CartError as exc:
        messages.error(request, str(exc))
    fallback = product.get_absolute_url()
    if not product.can_order:
        fallback = reverse("catalog:product_list") + f"#product-{product.pk}"
    return redirect(_safe_next(request, fallback))


@require_POST
def cart_update(request):
    try:
        for key, value in request.POST.items():
            if key.startswith("qty_"):
                product_id = int(key[4:])
                product = Product.objects.filter(pk=product_id).first()
                if not product:
                    continue
                try:
                    update_cart_item(request, product, value)
                except CartError as exc:
                    messages.error(request, f"{product.name} : {exc}")
        messages.success(request, "Votre panier a été mis à jour.")
    except (ValueError, TypeError):
        messages.error(request, "La mise à jour du panier a échoué.")
    return redirect("commerce:cart")


@require_POST
def cart_remove(request, product_id):
    remove_from_cart(request, product_id)
    messages.info(request, "Le produit a été retiré de votre panier.")
    return redirect("commerce:cart")


@require_POST
def cart_clear(request):
    clear_cart(request)
    messages.info(request, "Votre panier est maintenant vide.")
    return redirect("commerce:cart")


# ---------------------------------------------------------------------------
# Tunnel de commande
# ---------------------------------------------------------------------------
def _cart_guard(request):
    cart = get_cart(request)
    if not cart["lines"]:
        messages.info(request, "Votre panier est vide : choisissez d’abord vos produits.")
        return cart, redirect("catalog:product_list")
    if not cart["all_orderable"]:
        messages.error(request, "Certains produits de votre panier ne sont plus disponibles dans la quantité demandée. Ajustez votre panier pour continuer.")
        return cart, redirect("commerce:cart")
    return cart, None


def _delivery_initial(request):
    saved = request.session.get(CHECKOUT_DELIVERY) or {}
    zone = None
    if saved.get("zone_id"):
        zone = DeliveryZone.objects.filter(pk=saved["zone_id"], is_active=True).first()
    initial = {
        "fulfillment": saved.get("fulfillment", Order.Fulfillment.DELIVERY),
        "delivery_date": saved.get("delivery_date") or (timezone.localdate() + timedelta(days=1)).isoformat(),
        "delivery_slot": saved.get("delivery_slot", Order.Slot.MORNING),
    }
    if zone:
        initial["zone"] = zone.pk
    return initial


def _delivery_from_session(request):
    saved = request.session.get(CHECKOUT_DELIVERY)
    if not saved:
        return None
    zone = None
    if saved.get("zone_id"):
        zone = DeliveryZone.objects.filter(pk=saved["zone_id"], is_active=True).first()
    fulfillment = saved.get("fulfillment")
    if fulfillment not in {Order.Fulfillment.DELIVERY, Order.Fulfillment.PICKUP}:
        return None
    if fulfillment == Order.Fulfillment.DELIVERY and not zone:
        return None
    try:
        delivery_date = date.fromisoformat(saved.get("delivery_date", ""))
    except ValueError:
        return None
    if delivery_date < timezone.localdate():
        return None
    return {
        "fulfillment": fulfillment, "zone": zone, "delivery_date": delivery_date,
        "delivery_slot": saved.get("delivery_slot", Order.Slot.MORNING),
        "slot_label": dict(Order.Slot.choices).get(
            saved.get("delivery_slot", Order.Slot.MORNING), "Créneau à confirmer"
        ),
    }


def _contact_from_session(request):
    saved = request.session.get(CHECKOUT_CONTACT)
    return saved if isinstance(saved, dict) else {}


def _totals_with_delivery(request, delivery):
    cart = get_cart(request)
    fee = delivery["zone"].fee_xof if delivery and delivery["fulfillment"] == "delivery" and delivery["zone"] else 0
    total = cart["subtotal"] + fee
    due_now = fee + cart["in_stock_total"] + cart["preorder_deposit"]
    return cart, fee, total, due_now


def _require_step(request, step):
    if step == "contact" and not _delivery_from_session(request):
        messages.info(request, "Choisissez d’abord votre mode de réception.")
        return redirect("commerce:checkout_delivery")
    if step == "payment":
        if not _delivery_from_session(request):
            messages.info(request, "Choisissez d’abord votre mode de réception.")
            return redirect("commerce:checkout_delivery")
        if not _contact_from_session(request):
            messages.info(request, "Renseignez vos coordonnées pour continuer.")
            return redirect("commerce:checkout_contact")
    return None


def checkout_delivery(request):
    cart, redirect_response = _cart_guard(request)
    if redirect_response:
        return redirect_response
    if request.method == "POST":
        form = CheckoutDeliveryForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            request.session[CHECKOUT_DELIVERY] = {
                "fulfillment": data["fulfillment"],
                "zone_id": data["zone"].pk if data["zone"] else None,
                "delivery_date": data["delivery_date"].isoformat(),
                "delivery_slot": data["delivery_slot"],
            }
            request.session.modified = True
            return redirect("commerce:checkout_contact")
    else:
        form = CheckoutDeliveryForm(initial=_delivery_initial(request))
    zones = DeliveryZone.objects.filter(is_active=True)
    return render(request, "commerce/checkout_delivery.html", {
        "form": form, "cart": cart, "zones": zones, "step": 1,
    })


def checkout_contact(request):
    cart, redirect_response = _cart_guard(request)
    if redirect_response:
        return redirect_response
    guard = _require_step(request, "contact")
    if guard:
        return guard
    delivery = _delivery_from_session(request)
    saved = _contact_from_session(request)
    if request.method == "POST":
        data = request.POST.copy()
        data["needs_delivery"] = "1" if delivery["fulfillment"] == "delivery" else "0"
        form = CheckoutContactForm(data)
        if form.is_valid():
            cleaned = form.cleaned_data.copy()
            cleaned.pop("needs_delivery", None)
            request.session[CHECKOUT_CONTACT] = cleaned
            request.session.modified = True
            return redirect("commerce:checkout_payment")
    else:
        initial = {
            "first_name": request.user.first_name or saved.get("first_name", ""),
            "last_name": request.user.last_name or saved.get("last_name", ""),
            "email": request.user.email or saved.get("email", ""),
            "phone": getattr(getattr(request.user, "profile", None), "phone", "") or saved.get("phone", ""),
            "company_name": saved.get("company_name", ""),
            "address": saved.get("address", "") or getattr(getattr(request.user, "profile", None), "address", ""),
            "city": saved.get("city", "") or getattr(getattr(request.user, "profile", None), "city", ""),
            "instructions": saved.get("instructions", ""),
        }
        form = CheckoutContactForm(initial=initial)
    cart, fee, total, due_now = _totals_with_delivery(request, delivery)
    return render(request, "commerce/checkout_contact.html", {
        "form": form, "cart": cart, "delivery": delivery, "delivery_fee": fee,
        "total": total, "due_now": due_now, "step": 2,
    })


def checkout_payment(request):
    cart, redirect_response = _cart_guard(request)
    if redirect_response:
        return redirect_response
    guard = _require_step(request, "payment")
    if guard:
        return guard
    delivery = _delivery_from_session(request)
    contact = _contact_from_session(request)
    cart, fee, total, due_now = _totals_with_delivery(request, delivery)
    payment_form = PaymentForm(
        request.POST or None, has_preorder=cart["has_preorder"], is_pro=cart["is_pro"], demo_mode=settings.DEMO_MODE,
    )
    if request.method == "POST" and payment_form.is_valid():
        data = payment_form.cleaned_data
        try:
            order, _payment_tx = create_order_from_cart(
                request,
                fulfillment=delivery["fulfillment"], zone=delivery["zone"],
                delivery_date=delivery["delivery_date"], delivery_slot=delivery["delivery_slot"],
                contact=contact, payment_method=data["payment_method"],
                wants_recurring=data.get("wants_recurring", False),
                recurrence_frequency=data.get("recurrence_frequency", "") if data.get("wants_recurring") else "",
                notify_whatsapp=data.get("notify_whatsapp", False),
            )
        except (CheckoutError, CartError) as exc:
            messages.error(request, str(exc))
        else:
            request.session.pop(CHECKOUT_DELIVERY, None)
            request.session.pop(CHECKOUT_CONTACT, None)
            request.session.modified = True
            if order.status == Order.Status.PENDING_PAYMENT:
                return redirect(reverse("commerce:demo_gateway", args=[order.ref]) + f"?token={order.access_token}")
            queue_order_notifications(order)
            messages.success(request, f"Commande {order.ref} confirmée. Merci pour votre confiance !")
            return redirect(reverse("commerce:confirmation", args=[order.ref]) + f"?token={order.access_token}")
    contact_name = f"{contact.get('first_name', '')} {contact.get('last_name', '')}".strip()
    return render(request, "commerce/checkout_payment.html", {
        "form": payment_form, "cart": cart, "delivery": delivery, "contact": contact,
        "contact_name": contact_name, "delivery_fee": fee, "total": total, "due_now": due_now,
        "step": 3, "demo_mode": settings.DEMO_MODE,
    })


# ---------------------------------------------------------------------------
# Paiement de démonstration, confirmation, facture
# ---------------------------------------------------------------------------
def _token_matches(order, token):
    return bool(token) and str(order.access_token) == str(token)


def _can_view_order(request, order, token=""):
    if request.user.is_authenticated and (request.user.is_staff or order.user_id == request.user.id):
        return True
    return _token_matches(order, token)


def demo_gateway(request, ref):
    if not settings.DEMO_MODE:
        raise Http404("Le simulateur de paiement est désactivé.")
    order = get_object_or_404(Order.objects.select_related("zone"), ref=ref)
    token = request.GET.get("token", "")
    if not _token_matches(order, token):
        raise Http404("Lien de paiement invalide.")
    tx = order.transactions.filter(status=PaymentTransaction.Status.INITIATED).order_by("-created_at").first()
    if order.is_confirmed:
        return redirect(reverse("commerce:confirmation", args=[order.ref]) + f"?token={order.access_token}")
    if not tx or order.status not in {Order.Status.PENDING_PAYMENT, Order.Status.PAYMENT_FAILED}:
        messages.info(request, "Cette commande n’est plus en attente de paiement.")
        return redirect(reverse("commerce:confirmation", args=[order.ref]) + f"?token={order.access_token}")
    if request.method == "POST":
        action = request.POST.get("action")
        try:
            if action == "success":
                mark_transaction_success(order.pk, tx.pk)
                order.refresh_from_db()
                payment_tx = order.transactions.get(pk=tx.pk)
                queue_order_notifications(order, payment_tx)
                messages.success(request, "Paiement de démonstration accepté. Votre commande est confirmée.")
            elif action in {"fail", "cancel"}:
                mark_transaction_failed(order.pk, tx.pk, status=PaymentTransaction.Status.CANCELLED if action == "cancel" else PaymentTransaction.Status.FAILED)
                messages.warning(request, "Le paiement de démonstration n’a pas abouti. Aucun montant réel n’a été débité.")
            else:
                messages.error(request, "Action inconnue.")
                return redirect(reverse("commerce:demo_gateway", args=[order.ref]) + f"?token={order.access_token}")
        except PaymentError as exc:
            messages.error(request, str(exc))
            return redirect(reverse("commerce:confirmation", args=[order.ref]) + f"?token={order.access_token}")
        return redirect(reverse("commerce:confirmation", args=[order.ref]) + f"?token={order.access_token}")
    method_display = order.get_payment_method_display()
    return render(request, "commerce/demo_gateway.html", {
        "order": order, "tx": tx, "token": token, "method_display": method_display,
    })


def confirmation(request, ref):
    order = get_object_or_404(Order.objects.select_related("zone").prefetch_related("items", "transactions"), ref=ref)
    token = request.GET.get("token", "")
    if not _can_view_order(request, order, token):
        raise Http404("Commande introuvable.")
    latest_tx = order.transactions.order_by("-created_at").first()
    gateway_url = ""
    if order.status in {Order.Status.PENDING_PAYMENT, Order.Status.PAYMENT_FAILED} and order.payment_method != Order.PaymentMethod.COD and settings.DEMO_MODE:
        gateway_url = reverse("commerce:demo_gateway", args=[order.ref]) + f"?token={order.access_token}"
    wa_message = (
        f"Bonjour AIN Farm, je viens de passer la commande {order.ref} "
        f"({order.total_xof:,} FCFA). Je souhaite confirmer les détails.".replace(",", " ")
    )
    return render(request, "commerce/confirmation.html", {
        "order": order, "latest_tx": latest_tx, "gateway_url": gateway_url,
        "whatsapp_url": whatsapp_share_url(wa_message), "demo_mode": settings.DEMO_MODE,
        "token": token,
    })


def order_invoice(request, ref):
    order = get_object_or_404(Order.objects.select_related("zone"), ref=ref)
    token = request.GET.get("token", "")
    if not _can_view_order(request, order, token):
        raise Http404("Facture introuvable.")
    if not order.can_have_invoice:
        messages.error(request, "La facture sera disponible dès la confirmation de la commande.")
        url = reverse("commerce:confirmation", args=[order.ref])
        return redirect(url + (f"?token={token}" if token else ""))
    return invoice_pdf_response(order)


def invoice_download(request, ref):
    return order_invoice(request, ref)


@login_required
@require_POST
def payment_retry(request, ref):
    order = get_object_or_404(Order, ref=ref, user=request.user)
    try:
        tx = retry_payment(order)
        order.refresh_from_db()
    except PaymentError as exc:
        messages.error(request, str(exc))
        return redirect("accounts:order_detail", ref=order.ref)
    if settings.DEMO_MODE and tx:
        return redirect(reverse("commerce:demo_gateway", args=[order.ref]) + f"?token={order.access_token}")
    messages.info(request, "Le paiement en ligne n’est pas disponible. Choisissez le paiement à la livraison ou contactez-nous.")
    return redirect("accounts:order_detail", ref=order.ref)


# ---------------------------------------------------------------------------
# Devis, commandes professionnelles et relation commerciale
# ---------------------------------------------------------------------------
def professionals(request):
    products = list(Product.objects.filter(is_available=True, pro_price_xof__isnull=False).select_related("category")[:6])
    return render(request, "commerce/professionals.html", {"products": products})


def quote_request(request):
    if request.method == "POST":
        if rate_limited(request, "quote", 8, 900):
            messages.error(request, "Trop de demandes envoyées en peu de temps. Merci de réessayer dans quelques minutes.")
            return redirect("commerce:quote_request")
        form = QuoteRequestForm(request.POST)
        formset = QuoteItemFormSet(request.POST, prefix="items")
        if form.is_valid() and formset.is_valid():
            acquisition = acquisition_from_session(request.session)
            with transaction.atomic():
                quote = form.save(commit=False)
                quote.user = request.user if request.user.is_authenticated else None
                quote.source = acquisition.get("source", "")[:80]
                quote.medium = acquisition.get("medium", "")[:80]
                quote.campaign = acquisition.get("campaign", "")[:120]
                quote.referrer = acquisition.get("referrer", "")[:250]
                if is_configured():
                    quote.erp_status = QuoteRequest.ErpStatus.PENDING
                quote.save()
                for item_form in formset:
                    cleaned = getattr(item_form, "cleaned_data", None)
                    if not cleaned or cleaned.get("DELETE") or not cleaned.get("product"):
                        continue
                    product = cleaned["product"]
                    QuoteItem.objects.create(
                        quote=quote, product=product, product_name=product.name, unit=product.unit,
                        quantity=cleaned["quantity"], note=cleaned.get("note", ""),
                    )
            queue_quote_notifications(quote)
            try:
                transmit_quote(quote)
            except Exception:
                pass
            return redirect(reverse("commerce:quote_success", args=[quote.ref]) + f"?token={quote.access_token}")
    else:
        initial = {"request_type": request.GET.get("type", "quote") if request.GET.get("type") in {"quote", "order"} else "quote"}
        if request.user.is_authenticated:
            initial.update({
                "name": request.user.get_full_name() or request.user.first_name,
                "email": request.user.email,
                "phone": getattr(getattr(request.user, "profile", None), "phone", ""),
            })
            pro = getattr(request.user, "pro_account", None)
            if pro and pro.is_approved:
                initial.update({"organization": pro.company_name, "phone": pro.phone or initial.get("phone", "")})
        preset = None
        product_slug = request.GET.get("produit", "").strip()
        if product_slug:
            preset = Product.objects.filter(slug=product_slug, is_available=True).first()
        item_initial = [{"product": preset.pk, "quantity": max(float(preset.min_quantity), 1) if preset else ""}] if preset else [{}]
        form = QuoteRequestForm(initial=initial)
        formset = QuoteItemFormSet(initial=item_initial, prefix="items")
        if request.GET.get("type") == "order":
            form.fields["request_type"].initial = "order"
    if request.method == "POST":
        # Les données saisies restent affichées en cas d’erreur.
        pass
    return render(request, "commerce/quote_request.html", {"form": form, "formset": formset})


def _quote_or_404(request, ref, token):
    quote = get_object_or_404(QuoteRequest.objects.prefetch_related("items"), ref=ref)
    if not (_token_matches(quote, token) or (request.user.is_authenticated and (request.user.is_staff or quote.user_id == request.user.id))):
        raise Http404("Demande introuvable.")
    return quote


def quote_success(request, ref):
    token = request.GET.get("token", "")
    quote = _quote_or_404(request, ref, token)
    message = (
        f"Bonjour AIN Farm, je suis {quote.name}. Je viens d’envoyer la demande {quote.ref} "
        f"et souhaite en confirmer les modalités."
    )
    return render(request, "commerce/quote_success.html", {
        "quote": quote, "token": token, "whatsapp_url": whatsapp_share_url(message),
    })
