"""Services de commande, stock, paiement et notifications.

Toute la logique critique est ici, dans des transactions atomiques, afin que
les vues, l'administration et les tests partagent le même comportement.
"""
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import quote

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.urls import reverse
from django.utils import timezone

from catalog.models import Product
from core.notifications import send_notification

from .cart import CART_SESSION_KEY, add_to_cart, cart_raw, is_pro_user, to_decimal, validate_quantity
from .models import Order, OrderItem, PaymentTransaction, StockMovement


class CheckoutError(Exception):
    pass


class PaymentError(Exception):
    pass


def acquisition_from_session(session):
    data = session.get("acquisition") or {}
    return {
        "source": data.get("source", "direct")[:80],
        "medium": data.get("medium", "")[:80],
        "campaign": data.get("campaign", "")[:120],
        "referrer": data.get("referrer", "")[:250],
    }


def issue_invoice(order):
    if not order.invoice_number:
        order.invoice_number = f"FA-{timezone.localdate().year}-{order.pk:05d}"
        order.invoice_issued_at = timezone.now()
    return order.invoice_number


def _release_stock_locked(order, note):
    if not order.stock_reserved or order.stock_released_at:
        return False
    product_ids = [item.product_id for item in order.items.all()]
    products = {p.pk: p for p in Product.objects.select_for_update().filter(pk__in=sorted(product_ids))}
    for item in order.items.all():
        product = products.get(item.product_id)
        if not product:
            continue
        product.stock_quantity = product.stock_quantity + item.quantity
        product.save(update_fields=["stock_quantity", "updated_at"])
        StockMovement.objects.create(
            product=product, delta=item.quantity, reason=StockMovement.Reason.RELEASE,
            reference=order.ref, note=note,
        )
    order.stock_reserved = False
    order.stock_released_at = timezone.now()
    order.save(update_fields=["stock_reserved", "stock_released_at", "updated_at"])
    return True


@transaction.atomic
def create_order_from_cart(
    request, *, fulfillment, zone, delivery_date, delivery_slot, contact,
    payment_method, wants_recurring=False, recurrence_frequency="", notify_whatsapp=False,
):
    raw_cart = cart_raw(request.session)
    if not raw_cart:
        raise CheckoutError("Votre panier est vide.")
    if payment_method not in dict(Order.PaymentMethod.choices):
        raise CheckoutError("Choisissez un moyen de paiement.")
    if payment_method != Order.PaymentMethod.COD and not settings.DEMO_MODE:
        raise CheckoutError("Le paiement en ligne sera activé après raccordement du prestataire agréé. Choisissez le paiement à la livraison.")
    if fulfillment not in dict(Order.Fulfillment.choices) or fulfillment not in {"delivery", "pickup"}:
        raise CheckoutError("Choisissez la livraison ou le retrait à la ferme.")
    if fulfillment == "delivery":
        if not zone or not zone.is_active:
            raise CheckoutError("Choisissez une zone de livraison active.")
        if not (contact.get("address") or "").strip() or not (contact.get("city") or "").strip():
            raise CheckoutError("Renseignez l’adresse et la ville de livraison.")
    else:
        zone = None
    if not delivery_date:
        raise CheckoutError("Choisissez une date de livraison ou de retrait.")

    try:
        keys = sorted(int(k) for k in raw_cart)
    except ValueError:
        raise CheckoutError("Le panier est invalide. Merci de le recréer.")
    products = {
        p.pk: p for p in Product.objects.select_for_update().select_related("category").filter(pk__in=keys)
    }
    if len(products) != len(keys):
        raise CheckoutError("Un produit du panier n’est plus disponible. Merci de vérifier votre panier.")

    user = request.user if getattr(getattr(request, "user", None), "is_authenticated", False) else None
    is_pro = is_pro_user(user)
    lines, subtotal, has_preorder, payable_now = [], 0, False, 0
    for product_id in keys:
        product = products[product_id]
        qty = validate_quantity(product, raw_cart[str(product_id)])
        if not product.is_available:
            raise CheckoutError(f"{product.name} n’est plus commercialisé. Merci de vérifier votre panier.")
        unit_price = product.price_for(is_pro)
        line_total = int((Decimal(unit_price) * qty).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        is_preorder = product.is_preorder
        deposit = product.deposit_percent if is_preorder else 0
        if is_preorder:
            has_preorder = True
            payable_now += int((Decimal(line_total) * deposit / Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        else:
            payable_now += line_total
        lines.append({
            "product": product, "quantity": qty, "unit_price": unit_price, "line_total": line_total,
            "is_preorder": is_preorder, "deposit_percent": deposit,
            "expected_harvest_date": product.expected_harvest_date if is_preorder else None,
        })
        subtotal += line_total

    if payment_method == Order.PaymentMethod.COD:
        if has_preorder:
            raise CheckoutError("Les précommandes sont réglées en ligne (acompte), puis soldées à la réception. Le paiement à la livraison n’est pas disponible pour ce panier.")
        payable_now = 0
    delivery_fee = zone.fee_xof if zone else 0
    total = subtotal + delivery_fee
    amount_due_now = min(total, payable_now + delivery_fee) if payment_method != Order.PaymentMethod.COD else 0

    order = Order(
        user=user, first_name=contact["first_name"], last_name=contact["last_name"], email=contact["email"],
        phone=contact["phone"], company_name=contact.get("company_name", ""), fulfillment=fulfillment, zone=zone,
        address=contact.get("address", "") if fulfillment == "delivery" else "",
        city=contact.get("city", "") if fulfillment == "delivery" else "",
        instructions=contact.get("instructions", ""), delivery_date=delivery_date, delivery_slot=delivery_slot,
        payment_method=payment_method, payment_status=Order.PaymentStatus.PENDING, status=Order.Status.PENDING_PAYMENT,
        subtotal_xof=subtotal, delivery_fee_xof=delivery_fee, total_xof=total, amount_due_now_xof=amount_due_now,
        has_preorder=has_preorder, is_pro=is_pro,
        wants_recurring=bool(wants_recurring and is_pro), recurrence_frequency=(recurrence_frequency if is_pro else "")[:20],
        notify_whatsapp=bool(notify_whatsapp),
        **acquisition_from_session(request.session),
    )
    order.save()
    OrderItem.objects.bulk_create([
        OrderItem(
            order=order, product=line["product"], name=line["product"].name, unit=line["product"].unit,
            unit_price_xof=line["unit_price"], quantity=line["quantity"], line_total_xof=line["line_total"],
            is_preorder=line["is_preorder"], deposit_percent=line["deposit_percent"],
            expected_harvest_date=line["expected_harvest_date"],
        ) for line in lines
    ])
    for line in lines:
        product = line["product"]
        product.stock_quantity = product.stock_quantity - line["quantity"]
        product.save(update_fields=["stock_quantity", "updated_at"])
        StockMovement.objects.create(
            product=product, delta=-line["quantity"], reason=StockMovement.Reason.ORDER,
            reference=order.ref, note="Réservation à la création de commande",
        )

    payment_tx = None
    if payment_method == Order.PaymentMethod.COD:
        order.status = Order.Status.CONFIRMED
        order.payment_status = Order.PaymentStatus.COD_DUE
        issue_invoice(order)
        order.save(update_fields=["status", "payment_status", "invoice_number", "invoice_issued_at", "updated_at"])
    elif amount_due_now > 0:
        payment_tx = PaymentTransaction.objects.create(
            order=order, provider=payment_method, amount_xof=amount_due_now,
            status=PaymentTransaction.Status.INITIATED, payload={"mode": "demo"},
        )
    else:
        raise CheckoutError("Le montant à régler est nul. Vérifiez votre panier.")

    request.session[CART_SESSION_KEY] = {}
    request.session.modified = True
    return order, payment_tx


def _order_url(name, order):
    return settings.SITE_URL + reverse(name, args=[order.ref, order.access_token])


def _order_summary(order):
    lines = [f"• {item.name} : {item.quantity_display} {item.unit} — {item.line_total_xof:,} FCFA".replace(",", " ") for item in order.items.all()]
    return "\n".join(lines)


def queue_order_notifications(order, payment_tx=None):
    """Journalise les messages client et commercial. Idempotence non requise : appels maîtrisés par les vues."""
    ref = order.ref
    commercial = settings.COMMERCIAL_EMAIL
    if order.payment_method == Order.PaymentMethod.COD:
        customer_body = (
            f"Bonjour {order.first_name},\n\nVotre commande {ref} est confirmée.\n"
            f"Réception : {order.get_fulfillment_display()} le {order.delivery_date:%d/%m/%Y}.\n{_order_summary(order)}\n\n"
            f"Total : {order.total_xof:,} FCFA, à régler à la remise de la commande.\n"
            f"Suivi et facture : {_order_url('commerce:confirmation', order)}\n\nÀ très bientôt,\nL’équipe AIN Farm"
        ).replace(",", " ")
        send_notification(kind="order_confirmation", channel="email", recipient=order.email,
                          subject=f"Commande {ref} confirmée — AIN Farm", body=customer_body, reference=ref)
        if order.notify_whatsapp:
            send_notification(kind="order_confirmation", channel="whatsapp", recipient=order.phone,
                              subject=f"Commande {ref}", body=f"AIN Farm : votre commande {ref} est confirmée ({order.total_xof} FCFA à la livraison).", reference=ref)
        send_notification(kind="new_order", channel="email", recipient=commercial,
                          subject=f"[À traiter] Nouvelle commande {ref} — {order.total_xof} FCFA",
                          body=f"Nouvelle commande de {order.first_name} {order.last_name} ({order.phone}, {order.email}).\n"
                               f"{order.get_payment_method_display()} · {order.get_payment_status_display()}.\n{_order_summary(order)}\n"
                               f"Administration : {settings.SITE_URL}/gestion/", reference=ref)
    elif order.payment_status not in {Order.PaymentStatus.PAID, Order.PaymentStatus.DEPOSIT_PAID}:
        pay_url = _order_url("commerce:demo_gateway", order)
        customer_body = (
            f"Bonjour {order.first_name},\n\nVotre commande {ref} est enregistrée et le stock est réservé.\n"
            f"Montant à régler pour la confirmer : {order.amount_due_now_xof:,} FCFA.\n"
            f"Paiement sécurisé (démonstration) : {pay_url}\n"
            f"Réservation maintenue {settings.ORDER_RESERVATION_MINUTES} minutes.\n\nL’équipe AIN Farm"
        ).replace(",", " ")
        send_notification(kind="order_pending", channel="email", recipient=order.email,
                          subject=f"Finalisez votre commande {ref} — AIN Farm", body=customer_body, reference=ref)
        send_notification(kind="new_order", channel="email", recipient=commercial,
                          subject=f"Nouvelle commande à encaisser {ref} — {order.get_payment_method_display()}",
                          body=f"Commande de {order.first_name} {order.last_name} ({order.phone}, {order.email}).\n"
                               f"Statut : {order.get_payment_status_display()}.\n{_order_summary(order)}\n"
                               f"À traiter dans l’administration : {settings.SITE_URL}/gestion/", reference=ref)


def queue_payment_confirmed(order):
    ref = order.ref
    paid_label = "Acompte de précommande réglé" if order.payment_status == Order.PaymentStatus.DEPOSIT_PAID else "Commande payée"
    icount = order.amount_paid_xof
    body = (
        f"Bonjour {order.first_name},\n\n{paid_label} pour la commande {ref}.\nMontant encaissé : {icount:,} FCFA.\n"
        f"{_order_summary(order)}\nTotal : {order.total_xof:,} FCFA. Reste à régler : {order.amount_outstanding_xof:,} FCFA.\n"
        f"Suivi et facture : {_order_url('commerce:confirmation', order)}\n\nMerci de votre confiance,\nL’équipe AIN Farm"
    ).replace(",", " ")
    send_notification(kind="payment_confirmed", channel="email", recipient=order.email,
                      subject=f"Paiement confirmé — commande {ref}", body=body, reference=ref)
    if order.notify_whatsapp:
        send_notification(kind="payment_confirmed", channel="whatsapp", recipient=order.phone,
                          subject=f"Commande {ref} payée", body=f"AIN Farm : paiement de {icount} FCFA reçu pour {ref}. Merci !", reference=ref)
    send_notification(kind="payment_confirmed", channel="email", recipient=settings.COMMERCIAL_EMAIL,
                      subject=f"Paiement encaissé — {ref} ({icount} FCFA)", body=body, reference=ref)


@transaction.atomic
def mark_transaction_success(order_id, transaction_id):
    order = Order.objects.select_for_update().get(pk=order_id)
    tx = PaymentTransaction.objects.select_for_update().get(pk=transaction_id, order_id=order_id)
    if tx.status == PaymentTransaction.Status.SUCCEEDED:
        return order
    if order.payment_status in {Order.PaymentStatus.PAID, Order.PaymentStatus.DEPOSIT_PAID}:
        return order
    if not order.stock_reserved or order.status == Order.Status.CANCELLED:
        raise PaymentError("Cette commande n’est plus active : sa réservation a expiré. Merci de repasser commande.")
    if tx.amount_xof <= 0 or tx.amount_xof != order.amount_due_now_xof:
        raise PaymentError("Le montant de la transaction ne correspond pas à la commande.")
    tx.status = PaymentTransaction.Status.SUCCEEDED
    tx.payload = {**(tx.payload or {}), "result": "success", "confirmed_at": timezone.now().isoformat()}
    tx.save(update_fields=["status", "payload", "updated_at"])
    order.amount_paid_xof = tx.amount_xof
    order.paid_at = timezone.now()
    order.payment_status = (
        Order.PaymentStatus.PAID if order.amount_paid_xof >= order.total_xof else Order.PaymentStatus.DEPOSIT_PAID
    )
    order.status = Order.Status.CONFIRMED
    if not order.invoice_number:
        issue_invoice(order)
    order.save()
    return order


@transaction.atomic
def mark_transaction_failed(order_id, transaction_id, status=None):
    order = Order.objects.select_for_update().get(pk=order_id)
    tx = PaymentTransaction.objects.select_for_update().get(pk=transaction_id, order_id=order_id)
    if tx.status == PaymentTransaction.Status.SUCCEEDED:
        return order
    if order.payment_status in {Order.PaymentStatus.PAID, Order.PaymentStatus.DEPOSIT_PAID}:
        return order
    final_status = status if status in {
        PaymentTransaction.Status.FAILED, PaymentTransaction.Status.CANCELLED,
    } else PaymentTransaction.Status.FAILED
    result = "cancelled" if final_status == PaymentTransaction.Status.CANCELLED else "failed"
    tx.status = final_status
    tx.payload = {**(tx.payload or {}), "result": result, f"{result}_at": timezone.now().isoformat()}
    tx.save(update_fields=["status", "payload", "updated_at"])
    order.payment_status = Order.PaymentStatus.FAILED
    order.status = Order.Status.PAYMENT_FAILED
    order.save(update_fields=["payment_status", "status", "updated_at"])
    return order


@transaction.atomic
def retry_payment(order):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.payment_status in {Order.PaymentStatus.PAID, Order.PaymentStatus.DEPOSIT_PAID}:
        return None
    if not order.stock_reserved or order.status == Order.Status.CANCELLED:
        raise PaymentError("La réservation a expiré. Merci de repasser commande.")
    if order.amount_due_now_xof <= 0 or order.payment_method == Order.PaymentMethod.COD:
        return None
    pending = order.transactions.filter(status=PaymentTransaction.Status.INITIATED).order_by("-created_at").first()
    if pending:
        return pending
    tx = PaymentTransaction.objects.create(
        order=order, provider=order.payment_method, amount_xof=order.amount_due_now_xof,
        status=PaymentTransaction.Status.INITIATED, payload={"mode": "demo", "retry": True},
    )
    order.status = Order.Status.PENDING_PAYMENT
    order.payment_status = Order.PaymentStatus.PENDING
    order.save(update_fields=["status", "payment_status", "updated_at"])
    return tx


@transaction.atomic
def cancel_pending_order(order, actor=None, note="Annulation"):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.status not in {Order.Status.PENDING_PAYMENT, Order.Status.PAYMENT_FAILED}:
        raise PaymentError("Seules les commandes non payées en attente peuvent être annulées ici.")
    _release_stock_locked(order, note)
    order.status = Order.Status.CANCELLED
    order.save(update_fields=["status", "updated_at"])
    return order


def release_expired_reservations(minutes=None, now=None):
    minutes = settings.ORDER_RESERVATION_MINUTES if minutes is None else minutes
    now = now or timezone.now()
    cutoff = now - timedelta(minutes=minutes)
    released = []
    with transaction.atomic():
        candidates = list(
            Order.objects.select_for_update().filter(
                status__in=[Order.Status.PENDING_PAYMENT, Order.Status.PAYMENT_FAILED],
                stock_reserved=True, created_at__lt=cutoff,
            ).values_list("pk", flat=True)
        )
        for pk in candidates:
            order = Order.objects.select_for_update().get(pk=pk)
            if _release_stock_locked(order, "Réservation expirée — délai de paiement dépassé"):
                order.status = Order.Status.CANCELLED
                order.save(update_fields=["status", "updated_at"])
                released.append(order.ref)
    return released


@transaction.atomic
def collect_cod_payment(order):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.payment_method != Order.PaymentMethod.COD or order.status == Order.Status.CANCELLED:
        raise PaymentError("Ce règlement à la livraison n’est pas encaissable.")
    if order.payment_status == Order.PaymentStatus.PAID:
        return order
    order.amount_paid_xof = order.total_xof
    order.paid_at = timezone.now()
    order.payment_status = Order.PaymentStatus.PAID
    order.save(update_fields=["amount_paid_xof", "paid_at", "payment_status", "updated_at"])
    return order


def reorder_into_cart(request, order):
    added, skipped = 0, []
    for item in order.items.select_related("product"):
        product = item.product
        try:
            if not product.can_order:
                raise CheckoutError("indisponible")
            qty = min(item.quantity, product.stock_quantity)
            step = product.step_quantity
            if step > 0:
                qty = (qty / step).to_integral_value(rounding="ROUND_FLOOR") * step
            qty = min(qty, product.stock_quantity)
            if qty < product.min_quantity:
                raise CheckoutError("stock insuffisant")
            add_to_cart(request, product, qty)
            added += 1
        except Exception:
            skipped.append(product.name)
    return added, skipped


def queue_quote_notifications(quote):
    commercial = settings.COMMERCIAL_EMAIL
    lines = "\n".join(f"• {item.product_name} : {item.quantity} {item.unit} {('— ' + item.note) if item.note else ''}".strip() for item in quote.items.all())
    date_label = quote.desired_date.strftime("%d/%m/%Y") if quote.desired_date else "à préciser"
    body = (
        f"Bonjour {quote.name},\n\nNous avons bien reçu votre {quote.get_request_type_display().lower()} {quote.ref}.\n"
        f"Lieu : {quote.delivery_location}. Date souhaitée : {date_label}.\n{lines}\n\n"
        f"Notre équipe revient vers vous sous 24 heures ouvrées.\n\nL’équipe AIN Farm"
    )
    send_notification(kind="quote_acknowledgement", channel="email", recipient=quote.email,
                      subject=f"Votre demande {quote.ref} est bien reçue — AIN Farm", body=body, reference=quote.ref)
    send_notification(kind="new_quote", channel="email", recipient=commercial,
                      subject=f"[À traiter] {quote.get_request_type_display()} {quote.ref} — {quote.name}",
                      body=f"Demande {quote.ref} de {quote.name} ({quote.email}, {quote.phone}), profil : {quote.get_buyer_type_display()}.\n"
                           f"Structure : {quote.organization or '—'}.\nLieu : {quote.delivery_location}. Date : {date_label}.\n{lines}\n\n"
                           f"Message : {quote.message or '—'}\nAdministration : {settings.SITE_URL}/gestion/", reference=quote.ref)


def whatsapp_share_url(text):
    encoded = quote(text)
    if settings.WHATSAPP_NUMBER:
        digits = "".join(ch for ch in settings.WHATSAPP_NUMBER if ch.isdigit())
        return f"https://wa.me/{digits}?text={encoded}"
    return f"https://wa.me/?text={encoded}"
