import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("consultations", "0001_initial")]
    operations = [
        migrations.CreateModel(
            name="Prescription",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("patient_name", models.CharField(blank=True, max_length=160)),
                ("medications", models.TextField(help_text="Une ligne par médicament : nom, dosage, voie, fréquence et durée.", max_length=6000)),
                ("instructions", models.TextField(blank=True, max_length=3000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("professional", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="prescriptions", to="consultations.professionalprofile")),
                ("session", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="prescriptions", to="consultations.consultationsession")),
            ],
            options={"ordering": ["-created_at"]},
        ),
    ]
