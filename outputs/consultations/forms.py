"""Forms used by professional-facing workflows."""
from django import forms
from .models import Prescription


class PrescriptionForm(forms.ModelForm):
    class Meta:
        model = Prescription
        fields = ("patient_name", "medications", "instructions")
        widgets = {
            "patient_name": forms.TextInput(attrs={"autocomplete": "name", "placeholder": "Nom du patient (facultatif)"}),
            "medications": forms.Textarea(attrs={"rows": 7, "placeholder": "Un médicament par ligne\nEx. : Paracétamol — 500 mg — orale — 1 comprimé toutes les 8 h — 3 jours"}),
            "instructions": forms.Textarea(attrs={"rows": 4, "placeholder": "Conseils et consignes complémentaires"}),
        }
        labels = {
            "patient_name": "Nom du patient",
            "medications": "Médicaments et posologie",
            "instructions": "Instructions complémentaires",
        }
