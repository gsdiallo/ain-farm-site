from django import forms
from django.core.exceptions import ValidationError

from catalog.models import Product


class StyledFormMixin:
    """Ajoute des classes cohérentes aux widgets sans dépendance front."""

    def _apply_styles(self):
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.HiddenInput):
                continue
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "checkbox")
            elif isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault("class", "select")
            elif isinstance(widget, forms.RadioSelect):
                widget.attrs.setdefault("class", "radio-input")
            elif isinstance(widget, forms.Textarea):
                widget.attrs.setdefault("class", "input textarea")
            else:
                widget.attrs.setdefault("class", "input")


class StyledForm(StyledFormMixin, forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_styles()


class HoneypotMixin:
    """Champ invisible pour les robots ; les humains ne le remplissent jamais."""

    def clean_website(self):
        value = self.cleaned_data.get("website")
        if value:
            raise ValidationError("Votre message n’a pas pu être envoyé.")
        return value


class ContactForm(HoneypotMixin, StyledForm):
    name = forms.CharField(label="Nom et prénom", max_length=120, widget=forms.TextInput(attrs={"autocomplete": "name", "placeholder": "Aïssatou Diop"}))
    email = forms.EmailField(label="E-mail", widget=forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "vous@exemple.com"}))
    phone = forms.CharField(label="Téléphone (optionnel)", max_length=40, required=False, widget=forms.TextInput(attrs={"autocomplete": "tel", "placeholder": "+221 77 000 00 00"}))
    subject = forms.CharField(label="Objet", max_length=160, widget=forms.TextInput(attrs={"placeholder": "Demande d’information"}))
    message = forms.CharField(label="Votre message", min_length=10, widget=forms.Textarea(attrs={"rows": 5, "placeholder": "Dites-nous comment nous pouvons vous aider…"}))
    website = forms.CharField(required=False, widget=forms.HiddenInput, label="Site web")


class HarvestAlertForm(HoneypotMixin, StyledForm):
    email = forms.EmailField(label="Votre e-mail", widget=forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "vous@exemple.com"}))
    product = forms.ModelChoiceField(label="Produit", queryset=Product.objects.none(), required=False, empty_label="Toutes les prochaines récoltes")
    website = forms.CharField(required=False, widget=forms.HiddenInput, label="Site web")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(is_available=True).order_by("name")
        self.fields["product"].widget.attrs.update({"class": "select", "id": "alert-product"})
        self.fields["email"].widget.attrs["id"] = "alert-email"
