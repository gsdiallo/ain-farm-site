from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core.ratelimit import rate_limited
from commerce.models import Order
from commerce.services import cancel_pending_order, reorder_into_cart

from .forms import LoginForm, ProApplicationForm, ProfileForm, SignupForm
from .models import CustomerProfile, ProAccount


def _next_url(request, default):
    target = request.POST.get("next") or request.GET.get("next")
    if target and url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}):
        return target
    return default


def signup(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    if request.method == "POST":
        if rate_limited(request, "signup", 5, 1800):
            messages.error(request, "Trop de créations de compte en peu de temps. Merci de réessayer plus tard.")
            return redirect("accounts:signup")
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, f"Bienvenue {user.first_name} ! Votre compte AIN Farm est créé.")
            return redirect(_next_url(request, reverse("accounts:dashboard")))
    else:
        form = SignupForm()
    return render(request, "accounts/signup.html", {"form": form, "next": _next_url(request, "")})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")
    next_url = _next_url(request, "")
    if request.method == "POST":
        if rate_limited(request, "login", 12, 300):
            messages.error(request, "Trop de tentatives de connexion. Patientez cinq minutes.")
            return redirect("accounts:login")
        data = request.POST.copy()
        data["username"] = (data.get("username") or "").strip().lower()
        form = LoginForm(request, data=data)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Ravi de vous revoir, {user.first_name or 'à vous'}.")
            return redirect(next_url or reverse("accounts:dashboard"))
    else:
        form = LoginForm(request)
    return render(request, "accounts/login.html", {"form": form, "next": next_url})


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "Vous êtes déconnecté. À très bientôt.")
    return redirect("core:home")


@login_required
def dashboard(request):
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    orders = request.user.orders.select_related("zone").order_by("-created_at")
    pro = ProAccount.objects.filter(user=request.user).first()
    context = {
        "profile": profile, "orders": orders[:8], "orders_count": orders.count(),
        "total_spent": orders.aggregate(total=Sum("amount_paid_xof"))["total"] or 0,
        "active_orders": orders.filter(status__in=["confirmed", "preparing", "ready"]).count(),
        "pro": pro,
    }
    return render(request, "accounts/dashboard.html", context)


@login_required
def order_detail(request, ref):
    order = get_object_or_404(Order.objects.prefetch_related("items"), ref=ref, user=request.user)
    return render(request, "accounts/order_detail.html", {"order": order})


@login_required
def order_cancel(request, ref):
    if request.method != "POST":
        return redirect("accounts:order_detail", ref=ref)
    order = get_object_or_404(Order, ref=ref, user=request.user)
    try:
        cancel_pending_order(order, actor=request.user, note="Annulation demandée depuis l’espace client")
        messages.success(request, "Votre commande est annulée et le stock réservé a été libéré.")
    except Exception as exc:
        messages.error(request, str(exc))
    return redirect("accounts:order_detail", ref=ref)


@login_required
@require_POST
def reorder(request, ref):
    order = get_object_or_404(Order, ref=ref, user=request.user)
    added, skipped = reorder_into_cart(request, order)
    if added:
        messages.success(request, f"{added} produit(s) ajouté(s) à votre panier.")
    if skipped:
        messages.warning(request, "Non ajouté(s) faute de disponibilité : " + ", ".join(skipped) + ".")
    if not added:
        messages.error(request, "Aucun produit de cette commande n’est disponible pour le moment.")
        return redirect("accounts:order_detail", ref=ref)
    return redirect("commerce:cart")


@login_required
def profile(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Vos informations sont à jour.")
            return redirect("accounts:profile")
    else:
        form = ProfileForm(user=request.user)
    return render(request, "accounts/profile.html", {"form": form})


@login_required
def pro_account(request):
    existing = ProAccount.objects.filter(user=request.user).first()
    can_edit = existing is None or existing.status == ProAccount.Status.REJECTED
    if request.method == "POST":
        if not can_edit:
            messages.info(request, "Votre demande professionnelle est déjà enregistrée.")
            return redirect("accounts:pro_account")
        form = ProApplicationForm(request.POST, instance=existing)
        if form.is_valid():
            pro = form.save(commit=False)
            pro.user = request.user
            pro.status = ProAccount.Status.PENDING
            pro.reviewed_at = None
            pro.save()
            messages.success(request, "Votre demande de compte professionnel est envoyée. Nous revenons vers vous sous 24 h ouvrées.")
            return redirect("accounts:pro_account")
    else:
        form = ProApplicationForm(instance=existing) if can_edit else None
    return render(request, "accounts/pro_account.html", {"pro": existing, "form": form, "can_edit": can_edit})
