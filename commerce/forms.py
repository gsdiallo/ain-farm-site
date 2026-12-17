from datetime import timedelta

from django import forms
from django.conf import settings
from django.forms import formset_factory
from django.utils import timezone

from catalog.models import Product
from core.forms import HoneypotMixin, StyledForm, StyledFormMixin

from .models import DeliveryZone, Order, QuoteRequest

PHONE_HELP = "Indiquez un numéro joignable, avec l’indicatif si vous appelez depuis l’étranger."


class CheckoutDeliveryForm(StyledForm):
    fulfillment = forms.ChoiceField(
        label="Comment souhaitez-vous recevoir votre commande ?", choices=Order.Fulfillment.choices,
        widget=forms.RadioSelect(attrs={"class": "radio-input"}),
    )
    zone = forms.ModelChoiceField(
        label="Zone de livraison", queryset=DeliveryZone.objects.none(), required=False,
        empty_label="Choisir une zone",
    )
    delivery_date = forms.DateField(label="Date souhaitée", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    delivery_slot = forms.ChoiceField(label="Créneau", choices=Order.Slot.choices, widget=forms.RadioSelect(attrs={"class": "radio-input"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["zone"].queryset = DeliveryZone.objects.filter(is_active=True)
        self.fields["zone"].widget.attrs["class"] = "select"
        tomorrow = timezone.localdate() + timedelta(days=1)
        latest = timezone.localdate() + timedelta(days=60)
        self.fields["delivery_date"].widget.attrs.update({"min": tomorrow.isoformat(), "max": latest.isoformat()})
        if not self.is_bound:
            self.initial.setdefault("fulfillment", Order.Fulfillment.DELIVERY)
            self.initial.setdefault("delivery_date", tomorrow)
            self.initial.setdefault("delivery_slot", Order.Slot.MORNING)

    def clean_delivery_date(self):
        value = self.cleaned_data["delivery_date"]
        tomorrow = timezone.localdate() + timedelta(days=1)
        if value < tomorrow:
            raise forms.ValidationError("Choisissez une date à partir de demain.")
        if value > timezone.localdate() + timedelta(days=60):
            raise forms.ValidationError("Choisissez une date dans les 60 prochains jours.")
        return value

    def clean(self):
        data = super().clean()
        if data.get("fulfillment") == Order.Fulfillment.DELIVERY and not data.get("zone"):
            self.add_error("zone", "Choisissez votre zone de livraison pour calculer les frais.")
        return data


class CheckoutContactForm(StyledForm):
    first_name = forms.CharField(label="Prénom", max_length=80, widget=forms.TextInput(attrs={"autocomplete": "given-name"}))
    last_name = forms.CharField(label="Nom", max_length=80, widget=forms.TextInput(attrs={"autocomplete": "family-name"}))
    email = forms.EmailField(label="E-mail", widget=forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "vous@exemple.com"}))
    phone = forms.CharField(label="Téléphone", max_length=40, help_text=PHONE_HELP, widget=forms.TextInput(attrs={"autocomplete": "tel", "placeholder": "+221 77 000 00 00"}))
    company_name = forms.CharField(label="Entreprise / structure (optionnel)", max_length=150, required=False, widget=forms.TextInput(attrs={"autocomplete": "organization"}))
    address = forms.CharField(label="Adresse de livraison", max_length=220, required=False, widget=forms.TextInput(attrs={"autocomplete": "street-address", "placeholder": "Quartier, rue, point de repère"}))
    city = forms.CharField(label="Ville / quartier", max_length=100, required=False, widget=forms.TextInput(attrs={"autocomplete": "address-level2", "placeholder": "Ex. Mboro, Dakar, Thiès"}))
    instructions = forms.CharField(label="Instructions pour la livraison (optionnel)", max_length=300, required=False, widget=forms.TextInput(attrs={"placeholder": "Ex. appeler avant d’arriver"}))
    needs_delivery = forms.BooleanField(required=False, widget=forms.HiddenInput)

    def clean_phone(self):
        value = self.cleaned_data["phone"].strip()
        digits = [ch for ch in value if ch.isdigit()]
        if len(digits) < 9:
            raise forms.ValidationError("Ce numéro semble incomplet. Exemple : +221 77 123 45 67.")
        return value

    def clean(self):
        data = super().clean()
        if self.data.get("needs_delivery") == "1":
            if not (data.get("address") or "").strip():
                self.add_error("address", "L’adresse est nécessaire pour la livraison.")
            if not (data.get("city") or "").strip():
                self.add_error("city", "Indiquez la ville ou le quartier de livraison.")
        return data


class PaymentForm(forms.Form):
    payment_method = forms.ChoiceField(label="Comment souhaitez-vous régler ?", widget=forms.RadioSelect(attrs={"class": "payment-radio"}))

    def __init__(self, *args, has_preorder=False, is_pro=False, demo_mode=True, **kwargs):
        self.has_preorder = has_preorder
        self.is_pro = is_pro
        super().__init__(*args, **kwargs)
        choices = []
        if demo_mode:
            choices += [
                (Order.PaymentMethod.WAVE, "Wave — paiement mobile"),
                (Order.PaymentMethod.ORANGE, "Orange Money — paiement mobile"),
                (Order.PaymentMethod.CARD, "Carte bancaire — Visa / Mastercard"),
            ]
        if not has_preorder:
            choices.append((Order.PaymentMethod.COD, "Paiement à la livraison — en espèces"))
        self.fields["payment_method"].choices = choices
        self.fields["wants_recurring"] = forms.BooleanField(label="Je souhaite mettre en place une commande récurrente", required=False)
        self.fields["recurrence_frequency"] = forms.ChoiceField(
            label="Fréquence souhaitée", required=False,
            choices=[("", "Choisir une fréquence"), ("weekly", "Chaque semaine"), ("biweekly", "Toutes les deux semaines"), ("monthly", "Chaque mois")],
        )
        self.fields["notify_whatsapp"] = forms.BooleanField(label="Me prévenir par WhatsApp pour cette commande", required=False)
        for name in ("wants_recurring", "notify_whatsapp"):
            self.fields[name].widget.attrs["class"] = "checkbox"
        self.fields["recurrence_frequency"].widget.attrs["class"] = "select"
        self.fields["payment_method"].widget.attrs["class"] = "payment-radio"
        if has_preorder:
            self.fields["payment_method"].help_text = "Un acompte de précommande est demandé en ligne ; le solde sera réglé à la réception."

    def clean(self):
        data = super().clean()
        method = data.get("payment_method")
        if not method:
            raise forms.ValidationError("Choisissez un moyen de paiement pour continuer.")
        if self.has_preorder and method == Order.PaymentMethod.COD:
            self.add_error("payment_method", "Les précommandes ne sont pas éligibles au paiement à la livraison.")
        wants = data.get("wants_recurring")
        if wants and self.is_pro and not data.get("recurrence_frequency"):
            self.add_error("recurrence_frequency", "Précisez la fréquence souhaitée pour votre commande récurrente.")
        if not self.is_pro:
            data["wants_recurring"] = False
            data["recurrence_frequency"] = ""
        return data


class QuoteRequestForm(HoneypotMixin, StyledFormMixin, forms.ModelForm):
    class Meta:
        model = QuoteRequest
        fields = (
            "name", "email", "phone", "organization", "buyer_type", "request_type",
            "delivery_location", "desired_date", "message",
        )

    name = forms.CharField(label="Nom et prénom", max_length=120, widget=forms.TextInput(attrs={"autocomplete": "name", "placeholder": "Aïssatou Diop"}))
    email = forms.EmailField(label="E-mail", widget=forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "vous@exemple.com"}))
    phone = forms.CharField(label="Téléphone", max_length=40, widget=forms.TextInput(attrs={"autocomplete": "tel", "placeholder": "+221 77 000 00 00"}))
    organization = forms.CharField(label="Structure (optionnel)", max_length=150, required=False, widget=forms.TextInput(attrs={"autocomplete": "organization", "placeholder": "Restaurant, hôtel, boutique…"}))
    buyer_type = forms.ChoiceField(label="Vous êtes", choices=[("individual", "Particulier"), ("horeca", "Restaurant, hôtel ou cantine"), ("wholesaler", "Grossiste ou revendeur"), ("partner", "Partenaire ou financeur")])
    request_type = forms.ChoiceField(label="Votre demande", choices=[("quote", "Un devis"), ("order", "Une commande")])
    delivery_location = forms.CharField(label="Lieu de livraison ou de retrait", max_length=180, widget=forms.TextInput(attrs={"placeholder": "Ex. Dakar — Point E"}))
    desired_date = forms.DateField(label="Date souhaitée (optionnel)", required=False, widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    message = forms.CharField(label="Précisions (optionnel)", required=False, widget=forms.Textarea(attrs={"rows": 4, "placeholder": "Contraintes de livraison, fréquence, calibres, conditionnement…"}))
    website = forms.CharField(required=False, widget=forms.HiddenInput, label="Site web")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        tomorrow = timezone.localdate() + timedelta(days=1)
        self.fields["desired_date"].widget.attrs["min"] = tomorrow.isoformat()
        for name in ("buyer_type", "request_type"):
            self.fields[name].widget.attrs["class"] = "select"

    def clean_phone(self):
        value = self.cleaned_data["phone"].strip()
        digits = [ch for ch in value if ch.isdigit()]
        if len(digits) < 9:
            raise forms.ValidationError("Ce numéro semble incomplet. Exemple : +221 77 123 45 67.")
        return value

    def clean_desired_date(self):
        value = self.cleaned_data.get("desired_date")
        if value and value < timezone.localdate() + timedelta(days=1):
            raise forms.ValidationError("Choisissez une date à partir de demain, ou laissez ce champ vide.")
        return value


class QuoteItemForm(StyledForm):
    product = forms.ModelChoiceField(label="Produit", queryset=Product.objects.none(), empty_label="Choisir un produit")
    quantity = forms.DecimalField(label="Quantité", min_value=0.01, max_value=100000, max_digits=10, decimal_places=2, widget=forms.NumberInput(attrs={"step": "0.5", "min": "0.5", "placeholder": "Ex. 10"}))
    note = forms.CharField(label="Précision (optionnel)", max_length=180, required=False, widget=forms.TextInput(attrs={"placeholder": "Calibre, conditionnement, fréquence…"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.select_related("category").order_by("category__order", "name")
        self.fields["product"].widget.attrs["class"] = "select"


class BaseQuoteItemFormSet(forms.BaseFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return
        active = [form for form in self.forms if form.cleaned_data and form.cleaned_data.get("product")]
        if not active:
            raise forms.ValidationError("Ajoutez au moins un produit à votre demande.")


QuoteItemFormSet = formset_factory(QuoteItemForm, formset=BaseQuoteItemFormSet, extra=1, can_delete=True, max_num=15, validate_max=True)
