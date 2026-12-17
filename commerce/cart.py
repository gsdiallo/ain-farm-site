from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from catalog.models import Product

CART_SESSION_KEY = "cart"


class CartError(Exception):
    pass


def to_decimal(value):
    try:
        return Decimal(str(value).replace(",", ".").strip())
    except (InvalidOperation, ValueError, TypeError):
        raise CartError("Quantité invalide.")


def cart_raw(session):
    cart = session.get(CART_SESSION_KEY, {})
    return cart if isinstance(cart, dict) else {}


def is_pro_user(user):
    if not getattr(user, "is_authenticated", False):
        return False
    try:
        return user.pro_account.is_approved
    except Exception:
        return False


def validate_quantity(product, quantity):
    qty = to_decimal(quantity).quantize(Decimal("0.01"))
    if qty <= 0:
        raise CartError("Choisissez une quantité positive.")
    if qty < product.min_quantity:
        raise CartError(f"La quantité minimale pour {product.name} est de {product.min_display} {product.unit}.")
    step = product.step_quantity
    if step > 0 and (qty / step) != (qty / step).to_integral_value():
        raise CartError(f"Pour {product.name}, commandez par palier de {product.step_display} {product.unit}.")
    if qty > product.stock_quantity:
        raise CartError(f"Disponibilité insuffisante pour {product.name} : {product.stock_display} {product.unit} disponibles.")
    return qty


def add_to_cart(request, product, quantity=None):
    if not product.is_available:
        raise CartError(f"{product.name} n’est pas disponible à la commande pour le moment.")
    qty = to_decimal(quantity) if quantity not in (None, "") else product.min_quantity
    cart = dict(cart_raw(request.session))
    current = to_decimal(cart.get(str(product.pk), "0"))
    new_qty = validate_quantity(product, current + qty)
    cart[str(product.pk)] = str(new_qty)
    request.session[CART_SESSION_KEY] = cart
    request.session.modified = True
    return new_qty


def update_cart_item(request, product, quantity):
    cart = dict(cart_raw(request.session))
    key = str(product.pk)
    if key not in cart:
        raise CartError("Ce produit n’est plus dans votre panier.")
    if quantity is None or str(quantity).strip() in {"0", "0.0", "0.00", ""}:
        cart.pop(key, None)
    else:
        cart[key] = str(validate_quantity(product, quantity))
    request.session[CART_SESSION_KEY] = cart
    request.session.modified = True
    return cart


def remove_from_cart(request, product_id):
    cart = dict(cart_raw(request.session))
    cart.pop(str(product_id), None)
    request.session[CART_SESSION_KEY] = cart
    request.session.modified = True


def clear_cart(request):
    request.session[CART_SESSION_KEY] = {}
    request.session.modified = True


def get_cart(request):
    """Retourne les lignes au prix courant et les totaux. Ne fait jamais confiance au client."""
    raw = cart_raw(request.session)
    ids = []
    for key in raw:
        if str(key).isdigit():
            ids.append(int(key))
    products = {p.pk: p for p in Product.objects.select_related("category").filter(pk__in=ids)}
    is_pro = is_pro_user(getattr(request, "user", None))
    lines, invalid = [], []
    for key, raw_qty in raw.items():
        try:
            product = products.get(int(key))
        except (TypeError, ValueError):
            product = None
        if not product:
            invalid.append(str(key))
            continue
        try:
            qty = to_decimal(raw_qty)
        except CartError:
            invalid.append(str(key))
            continue
        unit_price = product.price_for(is_pro)
        line_total = int((Decimal(unit_price) * qty).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        lines.append({
            "product": product,
            "quantity": qty,
            "quantity_display": Product._format_quantity(qty),
            "unit_price": unit_price,
            "public_price": product.price_xof,
            "line_total": line_total,
            "is_preorder": product.is_preorder,
            "orderable": product.can_order and qty <= product.stock_quantity and qty >= product.min_quantity,
            "stock_issue": product.can_order and qty > product.stock_quantity,
            "unavailable": not product.can_order,
            "deposit_due": (
                int((Decimal(line_total) * product.deposit_percent / Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
                if product.is_preorder else line_total
            ),
        })
    subtotal = sum(line["line_total"] for line in lines if not line["unavailable"])
    preorder_lines = [line for line in lines if line["is_preorder"] and not line["unavailable"]]
    has_preorder = bool(preorder_lines)
    deposit_total = sum(line["deposit_due"] for line in preorder_lines)
    in_stock_total = sum(line["line_total"] for line in lines if not line["is_preorder"] and not line["unavailable"])
    pro_savings = sum((line["public_price"] - line["unit_price"]) * line["quantity"] for line in lines if not line["unavailable"])
    return {
        "lines": lines,
        "invalid": invalid,
        "is_pro": is_pro,
        "subtotal": subtotal,
        "preorder_deposit": deposit_total,
        "in_stock_total": in_stock_total,
        "has_preorder": has_preorder,
        "pro_savings": int(pro_savings),
        "all_orderable": bool(lines) and all(line["orderable"] for line in lines),
    }


def add_cart_to_session(request, product, quantity):
    """Ajout sans validation de stock (utilisé au renouvellement, borné ensuite)."""
    cart = dict(cart_raw(request.session))
    key = str(product.pk)
    current = to_decimal(cart.get(key, "0"))
    cart[key] = str(current + to_decimal(quantity))
    request.session[CART_SESSION_KEY] = cart
