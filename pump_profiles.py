
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'alumni_bridge_project.settings')
django.setup()

from django.contrib.auth.models import User
from portal.models import *
from datetime import date, time

admin = User.objects.get(username='admin@alumnibridge.local')
staff = User.objects.get(username='staff@alumnibridge.local')
alumni = User.objects.get(username='arun@alumnibridge.local')
student = User.objects.get(username='student@alumnibridge.local')

# Mock Interviews
MockInterview.objects.create(student=student, interviewer=alumni, interview_type='technical', status='scheduled', scheduled_date=date.today(), scheduled_time=time(14,0))
MockInterview.objects.create(student=student, interviewer=staff, interview_type='hr', status='completed', score=85, feedback='Good communication', scheduled_date=date.today(), scheduled_time=time(10,0))

# Notifications
Notification.objects.create(target=student, title='Interview Scheduled', message='Your mock interview with Arun is scheduled.', is_read=False)
Notification.objects.create(target=alumni, title='New Connection', message='You have 5 new connection requests.', is_read=False)
Notification.objects.create(target=staff, title='Event Popularity', message='Your event has 50+ registrations.', is_read=False)
Notification.objects.create(target=admin, title='System Update', message='System is running smoothly.', is_read=False)

ResumeUpload.objects.create(student=student, title='SDE Resume', score=85, status='Good')
print('DONE')

