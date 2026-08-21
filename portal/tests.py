
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from .models import ConnectionRequest, EventRegistration, Notification, UserProfile, Job, Event, Department
from .utils import validate_image_upload
from .chatbot import reply

class AlumniBridgeSmokeTests(TestCase):
    def setUp(self):
        self.dept = Department.objects.create(name='Computer Applications', code='MCA')
        self.student = User.objects.create_user('student@test.com', 'student@test.com', 'pass12345', first_name='Student')
        UserProfile.objects.create(user=self.student, role='student', approval_status='verified', department=self.dept, email_verified=True)
        self.alumni = User.objects.create_user('alumni@test.com', 'alumni@test.com', 'pass12345', first_name='Alumni')
        UserProfile.objects.create(user=self.alumni, role='alumni', approval_status='verified', department=self.dept, company='Zoho', job_role='Developer', available_for_mentorship=True)
        self.staff = User.objects.create_user('staff@test.com', 'staff@test.com', 'pass12345', first_name='Staff')
        UserProfile.objects.create(user=self.staff, role='staff', approval_status='verified', department=self.dept)
        self.admin = User.objects.create_user('admin@test.com', 'admin@test.com', 'pass12345', first_name='Admin')
        UserProfile.objects.create(user=self.admin, role='admin', approval_status='verified', department=self.dept)

    def test_login_and_student_dashboard(self):
        self.client.login(username='student@test.com', password='pass12345')
        response = self.client.get(reverse('student_dashboard'))
        self.assertEqual(response.status_code, 200)

    def test_role_security_blocks_student_from_admin_dashboard(self):
        self.client.login(username='student@test.com', password='pass12345')
        response = self.client.get(reverse('admin_dashboard'), follow=True)
        self.assertContains(response, 'permission', status_code=200)

    def test_alumni_can_post_job(self):
        self.client.login(username='alumni@test.com', password='pass12345')
        response = self.client.post(reverse('job_create'), {'title':'Developer Intern','company':'Zoho','job_type':'internship','location':'Chennai','ctc':'20k','skills_required':'Python','eligibility':'MCA','description':'Build web apps','status':'open'}, follow=True)
        self.assertEqual(Job.objects.count(), 1)
        self.assertEqual(response.status_code, 200)

    def test_staff_can_create_event(self):
        self.client.login(username='staff@test.com', password='pass12345')
        response = self.client.post(reverse('event_create'), {'title':'Webinar','event_type':'webinar','description':'Career session','date':'2030-01-01','start_time':'10:00','end_time':'11:00','venue':'Hall','is_published':'on'}, follow=True)
        self.assertEqual(Event.objects.count(), 1)
        self.assertEqual(response.status_code, 200)

    def test_get_cannot_logout_or_register_for_event(self):
        self.client.login(username='student@test.com', password='pass12345')
        event = Event.objects.create(title='Webinar', description='Career session', date='2030-01-01', start_time='10:00', created_by=self.staff)

        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.assertEqual(self.client.get(reverse('event_register', args=[event.pk])).status_code, 405)
        self.assertFalse(EventRegistration.objects.filter(event=event, user=self.student).exists())

    def test_connection_actions_are_post_only_and_receiver_owned(self):
        connection = ConnectionRequest.objects.create(sender=self.student, receiver=self.alumni)
        self.client.login(username='alumni@test.com', password='pass12345')

        self.assertEqual(self.client.get(reverse('update_connection', args=[connection.pk, 'accepted'])).status_code, 405)
        self.client.login(username='staff@test.com', password='pass12345')
        self.assertEqual(self.client.post(reverse('update_connection', args=[connection.pk, 'accepted'])).status_code, 404)

    def test_notifications_are_isolated_to_the_target_user(self):
        notification = Notification.objects.create(target=self.alumni, title='Private', message='Only for alumni')
        self.client.login(username='student@test.com', password='pass12345')

        self.assertEqual(self.client.get(reverse('mark_notification_read', args=[notification.pk])).status_code, 405)
        self.assertEqual(self.client.post(reverse('mark_notification_read', args=[notification.pk])).status_code, 404)
        notification.refresh_from_db()
        self.assertFalse(notification.is_read)

    def test_invalid_image_content_is_rejected(self):
        upload = SimpleUploadedFile('photo.png', b'not-an-image', content_type='image/png')
        with self.assertRaises(ValidationError):
            validate_image_upload(upload)

    def test_chatbot_short_feature_questions_match_intents(self):
        questions = {
            'registration': 'register',
            'login': 'login',
            'jobs': 'jobs',
            'mentorship': 'mentorship',
            'events': 'events',
            'resume': 'resume review',
            'mock interview': 'mock interviews',
            'forum': 'forum',
            'chat': 'chat',
            'career roadmap': 'career roadmap',
            'digital id': 'digital ID',
            'notifications': 'notifications',
            'complaint': 'complaints',
            'directory': 'directories',
        }
        for expected, question in questions.items():
            with self.subTest(question=question):
                answer = reply(question)
                self.assertNotIn("Sorry, I didn't quite catch that", answer)
                self.assertTrue(answer)

    def test_chatbot_endpoint_requires_post_and_returns_json(self):
        self.assertEqual(self.client.get(reverse('chatbot_ask')).status_code, 405)
        response = self.client.post(reverse('chatbot_ask'), {'message': 'registration', 'lang': 'en'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('register', response.json()['reply'].lower())

    def test_chatbot_rejects_empty_and_oversized_messages(self):
        self.assertEqual(self.client.post(reverse('chatbot_ask'), {'message': '   '}).status_code, 400)
        self.assertEqual(self.client.post(reverse('chatbot_ask'), {'message': 'x' * 2001}).status_code, 400)

    def test_chatbot_returns_selected_tamil_and_thanglish(self):
        tamil = self.client.post(reverse('chatbot_ask'), {'message': 'எப்படி பதிவு செய்வது?', 'lang': 'ta'}).json()
        thanglish = self.client.post(reverse('chatbot_ask'), {'message': 'eppadi register panrathu?', 'lang': 'tn'}).json()
        self.assertEqual(tamil['lang'], 'ta')
        self.assertIn('பதிவு', tamil['reply'])
        self.assertEqual(thanglish['lang'], 'tn')
        self.assertIn('Register', thanglish['reply'])
        self.assertNotEqual(thanglish['reply'], tamil['reply'])

    def test_chatbot_is_safe_for_authenticated_user(self):
        self.client.login(username='student@test.com', password='pass12345')
        response = self.client.post(reverse('chatbot_ask'), {'message': 'notifications', 'lang': 'en'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('notification', response.json()['reply'].lower())

    def test_login_accepts_username_register_number_and_full_name(self):
        self.student.profile.register_number = '25MCR001'
        self.student.profile.save(update_fields=['register_number'])
        for identifier in ('student@test.com', 'Student', '25MCR001'):
            with self.subTest(identifier=identifier):
                self.client.logout()
                response = self.client.post(reverse('login'), {'username': identifier, 'password': 'pass12345'})
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.url, reverse('dashboard'))

    def test_login_accepts_email_identifier(self):
        response = self.client.post(reverse('login'), {'username': 'student@test.com', 'password': 'pass12345'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('dashboard'))

    def test_admin_management_routes_are_not_swallowed_by_django_admin(self):
        self.client.login(username='admin@test.com', password='pass12345')
        for route_name in ('users_admin', 'admin_logs', 'complaints_admin'):
            with self.subTest(route_name=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)

    def test_jobs_are_paginated(self):
        for index in range(21):
            Job.objects.create(
                title=f'Job {index}', company='Example', job_type='fulltime', location='Chennai',
                skills_required='Python', description='Test job', status='open', posted_by=self.alumni,
            )
        self.client.login(username='student@test.com', password='pass12345')
        response = self.client.get(reverse('jobs'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['jobs'].has_next())
        self.assertContains(response, 'Next')
