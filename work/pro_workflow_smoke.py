import os, sys
sys.path.insert(0, os.path.abspath('outputs'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'eresaka_project.settings')
import django
django.setup()
from django.contrib.auth import get_user_model
from django.test import Client
from consultations.models import Establishment, Prescription
User = get_user_model()
admin_user, _ = User.objects.get_or_create(username='admin-check', defaults={'is_staff': True, 'is_superuser': True})
admin_user.is_staff = admin_user.is_superuser = True
admin_user.set_password('Admin-Check-2026!')
admin_user.save()
client = Client()
client.force_login(admin_user)
admin_add = client.get('/admin/consultations/professionalprofile/add/')
print('admin profile form', admin_add.status_code, all(key in admin_add.content.decode() for key in ('username', 'password1', 'password2')))
establishment = Establishment.objects.get(name='Centre de santé e-resak@ (démo)')
created = client.post('/admin/consultations/professionalprofile/add/', {'username':'medecin-check','password1':'Clinique-Check-2026!','password2':'Clinique-Check-2026!','full_name':'Dr Test','role':'Médecin','establishment':establishment.pk})
print('admin create account+profile', created.status_code, User.objects.filter(username='medecin-check').exists())
pro = Client()
login_response = pro.post('/professional/login/', {'username':'demo-soignant','password':'Professional-Demo-2026'})
print('username login', login_response.status_code, login_response.get('Location'))
print('prescription form', pro.get('/professional/consultation/PITCH6/ordonnance/').status_code)
created_order = pro.post('/professional/consultation/PITCH6/ordonnance/', {'patient_name':'Patient test','medications':'Médicament test — 1 dose — 1 fois par jour','instructions':'Avec de l’eau'})
print('prescription saved', created_order.status_code, Prescription.objects.filter(session__session_code='PITCH6').exists())
print('print view', pro.get(created_order.get('Location')).status_code, b'Imprimer' in pro.get(created_order.get('Location')).content)
