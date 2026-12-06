"""Create a disposable pitch account and a ready-to-join demo session."""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from consultations.models import ConsultationSession, Establishment, ProfessionalProfile


class Command(BaseCommand):
    help = "Create the e-resak@ pitch login and PITCH6 patient session."

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Temporary password for the local pitch account")

    def handle(self, *args, **options):
        password = options["password"]
        if len(password) < 10:
            raise CommandError("Use a demo password with at least 10 characters.")
        establishment, _ = Establishment.objects.get_or_create(
            name="Centre de santé e-resak@ (démo)", defaults={"type": "clinic"}
        )
        user_model = get_user_model()
        user, _ = user_model.objects.get_or_create(
            username="demo-soignant",
            defaults={"email": "", "first_name": "Équipe", "last_name": "Démo"},
        )
        user.set_password(password)
        user.save()
        ProfessionalProfile.objects.update_or_create(
            user=user,
            defaults={"full_name": "Équipe de démonstration", "role": "Soignant·e", "establishment": establishment},
        )
        session, _ = ConsultationSession.objects.get_or_create(
            session_code="PITCH6",
            defaults={"establishment": establishment, "patient_language": "fr", "status": "waiting"},
        )
        session.establishment = establishment
        session.patient_language = "fr"
        session.status = "waiting"
        session.started_at = None
        session.ended_at = None
        session.save()
        self.stdout.write(self.style.SUCCESS("Démo créée : code patient PITCH6"))
        self.stdout.write("Nom d’utilisateur soignant : demo-soignant")
        self.stdout.write("La session PITCH6 apparaîtra dans le tableau de bord.")

