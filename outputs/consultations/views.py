"""Page and form handlers for the patient and professional workflows."""
from django.contrib import messages as flash_messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .forms import PrescriptionForm
from .models import ConsultationSession, Message, Prescription, ProfessionalProfile, make_session_code


def landing(request):
    return render(request, "landing.html")


def patient_home(request):
    return render(request, "patient_home.html")


def join_session(request):
    if request.method != "POST":
        return redirect("patient_home")
    code = request.POST.get("session_code", "").strip().upper()
    session = ConsultationSession.objects.filter(session_code=code, status__in=["waiting", "active"]).first()
    if not session:
        flash_messages.error(request, "Code introuvable ou consultation terminée. Vérifiez le code avec votre soignant.")
        return redirect("patient_home")
    if session.status == "waiting":
        session.status = "active"
        session.started_at = timezone.now()
    language = request.POST.get("language", "")
    if language in {"fr", "mg"}:
        session.patient_language = language
    session.save(update_fields=["status", "started_at", "patient_language"])
    request.session["patient_session"] = session.session_code
    return redirect("patient_consultation", session_code=session.session_code)


def patient_consultation(request, session_code):
    session = get_object_or_404(ConsultationSession, session_code=session_code)
    if session.status == "ended":
        return render(request, "session_ended.html", {"session": session})
    if request.session.get("patient_session") != session.session_code:
        return redirect("patient_home")
    return render(request, "patient_consultation.html", {"session": session, "chat_messages": session.messages.all()})


def patient_settings(request):
    return render(request, "patient_settings.html")


def professional_login(request):
    if request.user.is_authenticated:
        return redirect("professional_dashboard")
    if request.method == "POST":
        user = authenticate(request, username=request.POST.get("username", "").strip(), password=request.POST.get("password", ""))
        if user:
            login(request, user)
            return redirect("professional_dashboard")
        flash_messages.error(request, "Nom d’utilisateur ou mot de passe incorrect.")
    return render(request, "professional_login.html")


def professional_logout(request):
    logout(request)
    return redirect("landing")


@login_required
def professional_dashboard(request):
    profile = getattr(request.user, "professional_profile", None)
    sessions = ConsultationSession.objects.filter(status__in=["waiting", "active"])
    if request.user.is_superuser:
        pass
    elif profile and profile.establishment_id:
        sessions = sessions.filter(establishment=profile.establishment)
    else:
        sessions = sessions.none()
    return render(request, "professional_dashboard.html", {"sessions": sessions.select_related("establishment"), "profile": profile})


@login_required
@require_POST
def professional_create_session(request):
    profile = getattr(request.user, "professional_profile", None)
    if not profile or not profile.establishment_id:
        return HttpResponseForbidden("Un établissement doit être associé à votre profil professionnel.")
    language = request.POST.get("patient_language", "fr")
    if language not in {"fr", "mg"}:
        language = "fr"
    for _ in range(5):
        try:
            with transaction.atomic():
                session = ConsultationSession.objects.create(
                    session_code=make_session_code(),
                    establishment=profile.establishment,
                    patient_language=language,
                    status="waiting",
                )
            flash_messages.success(request, f"Consultation créée. Code patient : {session.session_code}")
            return redirect("professional_dashboard")
        except IntegrityError:
            continue
    flash_messages.error(request, "Impossible de créer un code unique. Réessayez.")
    return redirect("professional_dashboard")


@login_required
def professional_consultation(request, session_code):
    session = get_object_or_404(ConsultationSession, session_code=session_code)
    profile = getattr(request.user, "professional_profile", None)
    if not request.user.is_superuser and (not profile or not profile.establishment_id or session.establishment_id != profile.establishment_id):
        return HttpResponseForbidden("Cette consultation n'appartient pas à votre établissement.")
    return render(request, "professional_consultation.html", {"session": session, "chat_messages": session.messages.all(), "profile": profile})


def _professional_profile_for_session(request, session):
    profile = getattr(request.user, "professional_profile", None)
    if not profile:
        raise PermissionError("Un profil professionnel est requis pour cette action.")
    if not request.user.is_superuser and (not profile.establishment_id or profile.establishment_id != session.establishment_id):
        raise PermissionError("Cette consultation n'appartient pas à votre établissement.")
    return profile


@login_required
def professional_prescription(request, session_code):
    session = get_object_or_404(ConsultationSession, session_code=session_code)
    try:
        profile = _professional_profile_for_session(request, session)
    except PermissionError as error:
        return HttpResponseForbidden(str(error))
    if request.method == "POST":
        form = PrescriptionForm(request.POST)
        if form.is_valid():
            prescription = form.save(commit=False)
            prescription.session = session
            prescription.professional = profile
            prescription.save()
            return redirect("professional_prescription_detail", session_code=session.session_code, prescription_id=prescription.pk)
    else:
        form = PrescriptionForm()
    return render(request, "professional_prescription_form.html", {"session": session, "profile": profile, "form": form})


@login_required
def professional_prescription_detail(request, session_code, prescription_id):
    session = get_object_or_404(ConsultationSession, session_code=session_code)
    try:
        profile = _professional_profile_for_session(request, session)
    except PermissionError as error:
        return HttpResponseForbidden(str(error))
    prescription = get_object_or_404(Prescription, pk=prescription_id, session=session)
    if not request.user.is_superuser and prescription.professional_id != profile.id:
        return HttpResponseForbidden("Cette ordonnance appartient à un autre professionnel.")
    return render(request, "professional_prescription_detail.html", {"session": session, "profile": profile, "prescription": prescription})


@require_POST
def send_message(request, session_code):
    session = get_object_or_404(ConsultationSession, session_code=session_code)
    profile = getattr(request.user, "professional_profile", None) if request.user.is_authenticated else None
    is_professional = bool(request.user.is_authenticated and (request.user.is_superuser or profile))
    if not is_professional and request.session.get("patient_session") != session.session_code:
        return HttpResponseForbidden("Accès à cette consultation refusé.")
    if is_professional:
        if not request.user.is_superuser and (not profile.establishment_id or profile.establishment_id != session.establishment_id):
            return HttpResponseForbidden("Accès à cette consultation refusé.")
    content = request.POST.get("content", "").strip()
    if content and session.status != "ended":
        Message.objects.create(session=session, sender_type="professional" if is_professional else "patient", content=content[:2000], content_type="sign" if request.POST.get("content_type") == "sign" else "text")
    return redirect("professional_consultation" if is_professional else "patient_consultation", session_code=session.session_code)


@require_POST
def end_consultation(request, session_code):
    session = get_object_or_404(ConsultationSession, session_code=session_code)
    profile = getattr(request.user, "professional_profile", None) if request.user.is_authenticated else None
    is_professional = bool(request.user.is_authenticated and (request.user.is_superuser or profile))
    if not is_professional and request.session.get("patient_session") != session.session_code:
        return HttpResponseForbidden("Accès à cette consultation refusé.")
    if is_professional and not request.user.is_superuser:
        if not profile or not profile.establishment_id or profile.establishment_id != session.establishment_id:
            return HttpResponseForbidden("Accès à cette consultation refusé.")
    session.status = "ended"
    session.ended_at = timezone.now()
    session.save(update_fields=["status", "ended_at"])
    return redirect("professional_dashboard" if is_professional else "patient_home")


def accessibility(request):
    return render(request, "accessibility.html")
