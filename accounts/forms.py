from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from core.forms import HoneypotMixin, StyledForm, StyledFormMixin

from .models import CustomerProfile, ProAccount

User = get_user_model()


class SignupForm(HoneypotMixin, StyledFormMixin, UserCreationForm):
    first_name = forms.CharField(label="Prénom", max_length=80, widget=forms.TextInput(attrs={"autocomplete": "given-name"}))
    last_name = forms.CharField(label="Nom", max_length=80, widget=forms.TextInput(attrs={"autocomplete": "family-name"}))
    email = forms.EmailField(label="E-mail", widget=forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "vous@exemple.com"}))
    phone = forms.CharField(label="Téléphone", max_length=40, widget=forms.TextInput(attrs={"autocomplete": "tel", "placeholder": "+221 77 000 00 00"}))
    terms = forms.BooleanField(label="J’accepte les conditions générales de vente et la politique de confidentialité.", required=True)
    website = forms.CharField(required=False, widget=forms.HiddenInput, label="Site web")

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].label = "Mot de passe"
        self.fields["password2"].label = "Confirmer le mot de passe"
        self.fields["password1"].help_text = "Au moins 8 caractères, ni trop simple ni trop courant."
        self.fields["password1"].widget.attrs.update({"autocomplete": "new-password", "placeholder": "8 caractères minimum"})
        self.fields["password2"].widget.attrs.update({"autocomplete": "new-password", "placeholder": "Répétez votre mot de passe"})
        self._apply_styles()
        self.fields["terms"].widget.attrs.update({"class": "checkbox"})
        self.fields["website"].widget.attrs.pop("class", None)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Un compte existe déjà avec cette adresse. Connectez-vous plutôt.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data["email"].lower()
        user.email = self.cleaned_data["email"].lower()
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        if commit:
            user.save()
            CustomerProfile.objects.update_or_create(user=user, defaults={"phone": self.cleaned_data["phone"].strip()})
        return user


class LoginForm(StyledFormMixin, AuthenticationForm):
    username = forms.CharField(label="E-mail", widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True, "placeholder": "vous@exemple.com"}))
    password = forms.CharField(label="Mot de passe", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password", "placeholder": "Votre mot de passe"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_styles()
        self.error_messages["invalid_login"] = "E-mail ou mot de passe incorrect. Vérifiez vos identifiants."


class ProfileForm(StyledForm):
    first_name = forms.CharField(label="Prénom", max_length=80)
    last_name = forms.CharField(label="Nom", max_length=80)
    email = forms.EmailField(label="E-mail")
    phone = forms.CharField(label="Téléphone", max_length=40)
    address = forms.CharField(label="Adresse", max_length=200, required=False)
    city = forms.CharField(label="Ville / quartier", max_length=80, required=False)

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        if user and not self.is_bound:
            profile, _ = CustomerProfile.objects.get_or_create(user=user)
            self.initial = {
                "first_name": user.first_name, "last_name": user.last_name, "email": user.email,
                "phone": profile.phone, "address": profile.address, "city": profile.city,
            }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError("Cette adresse est déjà utilisée par un autre compte.")
        return email

    def save(self):
        user = self.user
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        user.email = self.cleaned_data["email"]
        user.username = self.cleaned_data["email"]
        user.save()
        CustomerProfile.objects.update_or_create(user=user, defaults={
            "phone": self.cleaned_data["phone"].strip(), "address": self.cleaned_data["address"].strip(),
            "city": self.cleaned_data["city"].strip(),
        })
        return user


class ProApplicationForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = ProAccount
        fields = ("company_name", "contact_name", "phone", "business_type", "estimated_volume", "products_needed")
        widgets = {
            "company_name": forms.TextInput(attrs={"placeholder": "Nom de votre établissement"}),
            "contact_name": forms.TextInput(attrs={"autocomplete": "name"}),
            "phone": forms.TextInput(attrs={"autocomplete": "tel", "placeholder": "+221 77 000 00 00"}),
            "estimated_volume": forms.TextInput(attrs={"placeholder": "Ex. 150 kg de légumes par semaine"}),
            "products_needed": forms.Textarea(attrs={"rows": 3, "placeholder": "Tomates, piments, aubergines… et volumes souhaités"}),
        }
        labels = {"company_name": "Raison sociale", "business_type": "Votre activité", "estimated_volume": "Volume mensuel estimé", "products_needed": "Produits recherchés (optionnel)"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_styles()
        self.fields["business_type"].widget.attrs["class"] = "select"
