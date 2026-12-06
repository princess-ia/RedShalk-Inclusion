"""Data models for facilities, consultations and their messages."""
import secrets
import string
from django.conf import settings
from django.db import models


class Establishment(models.Model):
    TYPES = [("hospital", "Hôpital"), ("clinic", "Clinique"), ("pharmacy", "Pharmacie"), ("administration", "Administration")]
    name = models.CharField(max_length=180)
    type = models.CharField(max_length=24, choices=TYPES, default="clinic")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class ProfessionalProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="professional_profile")
    establishment = models.ForeignKey(Establishment, on_delete=models.SET_NULL, null=True, blank=True, related_name="professionals")
    full_name = models.CharField(max_length=160)
    role = models.CharField(max_length=100, default="Soignant·e")

    def __str__(self):
        return self.full_name


def make_session_code():
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(6))


class ConsultationSession(models.Model):
    LANGUAGES = [("fr", "Français"), ("mg", "Malagasy")]
    STATUSES = [("waiting", "En attente"), ("active", "En cours"), ("ended", "Terminée")]
    establishment = models.ForeignKey(Establishment, on_delete=models.SET_NULL, null=True, blank=True, related_name="sessions")
    session_code = models.CharField(max_length=6, unique=True, default=make_session_code)
    patient_language = models.CharField(max_length=2, choices=LANGUAGES, default="fr")
    status = models.CharField(max_length=10, choices=STATUSES, default="waiting")
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Consultation {self.session_code}"


class Message(models.Model):
    SENDERS = [("patient", "Patient"), ("professional", "Soignant")]
    CONTENT_TYPES = [("text", "Texte"), ("sign", "Signe"), ("voice", "Voix")]
    session = models.ForeignKey(ConsultationSession, on_delete=models.CASCADE, related_name="messages")
    sender_type = models.CharField(max_length=16, choices=SENDERS)
    content = models.TextField(max_length=2000)
    content_type = models.CharField(max_length=10, choices=CONTENT_TYPES, default="text")
    confidence = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.get_sender_type_display()}: {self.content[:48]}"


class Prescription(models.Model):
    """Printable prescription drafted by an authenticated professional."""
    session = models.ForeignKey(ConsultationSession, on_delete=models.CASCADE, related_name="prescriptions")
    professional = models.ForeignKey(ProfessionalProfile, on_delete=models.PROTECT, related_name="prescriptions")
    patient_name = models.CharField(max_length=160, blank=True)
    medications = models.TextField(max_length=6000, help_text="Une ligne par médicament : nom, dosage, voie, fréquence et durée.")
    instructions = models.TextField(max_length=3000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Ordonnance · {self.session.session_code} · {self.created_at:%Y-%m-%d}"
