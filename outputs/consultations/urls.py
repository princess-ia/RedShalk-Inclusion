from django.urls import path
from . import views

urlpatterns = [
    path("", views.landing, name="landing"),
    path("patient/", views.patient_home, name="patient_home"),
    path("patient/join/", views.join_session, name="join_session"),
    path("patient/consultation/<str:session_code>/", views.patient_consultation, name="patient_consultation"),
    path("patient/settings/", views.patient_settings, name="patient_settings"),
    path("professional/login/", views.professional_login, name="professional_login"),
    path("professional/logout/", views.professional_logout, name="professional_logout"),
    path("professional/dashboard/", views.professional_dashboard, name="professional_dashboard"),
    path("professional/sessions/creer/", views.professional_create_session, name="professional_create_session"),
    path("professional/consultation/<str:session_code>/", views.professional_consultation, name="professional_consultation"),
    path("professional/consultation/<str:session_code>/ordonnance/", views.professional_prescription, name="professional_prescription"),
    path("professional/consultation/<str:session_code>/ordonnance/<int:prescription_id>/", views.professional_prescription_detail, name="professional_prescription_detail"),
    path("consultation/<str:session_code>/send/", views.send_message, name="send_message"),
    path("consultation/<str:session_code>/end/", views.end_consultation, name="end_consultation"),
    path("accessibilite/", views.accessibility, name="accessibility"),
]
