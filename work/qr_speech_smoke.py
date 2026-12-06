import os, sys
sys.path.insert(0, os.path.abspath('outputs'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','eresaka_project.settings')
import django
django.setup()
from django.test import Client
from consultations.models import ConsultationSession
c=Client()
r=c.post('/professional/login/', {'username':'demo-soignant','password':'Professional-Demo-2026'})
print('username login', r.status_code)
before=ConsultationSession.objects.count()
r=c.post('/professional/sessions/creer/', {})
print('create session', r.status_code, r.get('Location'), ConsultationSession.objects.count()==before+1)
r=c.get('/professional/dashboard/')
print('dashboard shows QR image canvas', r.status_code, b'data-qr-value' in r.content)
s=ConsultationSession.objects.order_by('-created_at').first()
r=c.get(f'/professional/consultation/{s.session_code}/')
print('professional chrome speech control', r.status_code, b'data-speech-lang' in r.content, 'Démarrer la transcription'.encode() in r.content)

