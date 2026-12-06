from django import forms
from django.contrib import admin
from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError
from .models import ConsultationSession, Establishment, Message, Prescription, ProfessionalProfile


@admin.register(ConsultationSession)
class SessionAdmin(admin.ModelAdmin):
    list_display = ("session_code", "patient_language", "status", "establishment", "created_at")
    list_filter = ("status", "patient_language", "establishment")
    search_fields = ("session_code",)


class ProfessionalProfileAddForm(forms.ModelForm):
    username = forms.CharField(label="Nom d’utilisateur", max_length=150, help_text="Identifiant utilisé à la connexion.")
    password1 = forms.CharField(label="Mot de passe", widget=forms.PasswordInput, help_text="Choisissez un mot de passe pour ce compte.")
    password2 = forms.CharField(label="Confirmer le mot de passe", widget=forms.PasswordInput)

    class Meta:
        model = ProfessionalProfile
        fields = ("full_name", "role", "establishment")

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if get_user_model().objects.filter(username__iexact=username).exists():
            raise ValidationError("Ce nom d’utilisateur est déjà utilisé.")
        return username

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password1")
        confirmation = cleaned.get("password2")
        if password and confirmation and password != confirmation:
            self.add_error("password2", "Les deux mots de passe ne correspondent pas.")
        if password:
            user = get_user_model()(username=cleaned.get("username", ""))
            try:
                password_validation.validate_password(password, user)
            except ValidationError as error:
                self.add_error("password1", error)
        return cleaned


class ProfessionalProfileChangeForm(forms.ModelForm):
    class Meta:
        model = ProfessionalProfile
        fields = ("full_name", "role", "establishment")


@admin.register(ProfessionalProfile)
class ProfessionalProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "username", "role", "establishment")
    list_filter = ("establishment", "role")
    search_fields = ("full_name", "user__username", "establishment__name")

    def get_form(self, request, obj=None, **kwargs):
        kwargs["form"] = ProfessionalProfileChangeForm if obj else ProfessionalProfileAddForm
        return super().get_form(request, obj, **kwargs)

    def get_fieldsets(self, request, obj=None):
        if obj is None:
            return (("Identifiants de connexion", {"fields": ("username", "password1", "password2")}),
                    ("Profil professionnel", {"fields": ("full_name", "role", "establishment")}))
        return (("Compte", {"fields": ("user",)}),
                ("Profil professionnel", {"fields": ("full_name", "role", "establishment")}))

    def get_readonly_fields(self, request, obj=None):
        return ("user",) if obj else ()

    @admin.display(description="Nom d’utilisateur", ordering="user__username")
    def username(self, obj):
        return obj.user.get_username()

    def save_model(self, request, obj, form, change):
        if not change:
            user = get_user_model().objects.create_user(
                username=form.cleaned_data["username"],
                password=form.cleaned_data["password1"],
            )
            obj.user = user
        super().save_model(request, obj, form, change)


admin.site.register(Establishment)
admin.site.register(Message)
admin.site.register(Prescription)
