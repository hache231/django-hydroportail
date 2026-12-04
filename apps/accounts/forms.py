from typing import TYPE_CHECKING, Any

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserChangeForm, UserCreationForm

from .models import User


class EmailNormalizationMixin:
    if TYPE_CHECKING:
        cleaned_data: dict[str, Any]
        instance: User

    def clean_email(self) -> str:
        email = self.cleaned_data["email"].strip().lower()
        queryset = User.objects.filter(email__iexact=email)
        if self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise forms.ValidationError("Un compte existe déjà avec cette adresse email.")
        return email


class SignUpForm(EmailNormalizationMixin, UserCreationForm):
    """Inscription : nom, prénom, email et mot de passe (validé par AUTH_PASSWORD_VALIDATORS)."""

    class Meta:
        model = User
        fields = ["first_name", "last_name", "email"]
        widgets = {
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("first_name", "last_name"):
            self.fields[name].required = True
        self.fields["password1"].widget.attrs["autocomplete"] = "new-password"
        self.fields["password2"].widget.attrs["autocomplete"] = "new-password"


class LoginForm(AuthenticationForm):
    username = forms.EmailField(
        label="Adresse email",
        widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"}),
    )

    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Adresse email ou mot de passe incorrect.",
    }

    def clean_username(self) -> str:
        return self.cleaned_data["username"].strip().lower()


class AdminUserCreationForm(EmailNormalizationMixin, UserCreationForm):
    class Meta:
        model = User
        fields = ["email", "first_name", "last_name"]


class AdminUserChangeForm(EmailNormalizationMixin, UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"
