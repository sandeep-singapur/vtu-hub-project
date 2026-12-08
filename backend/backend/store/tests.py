from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test import override_settings
from django.core import mail
from rest_framework.test import APIClient
from unittest.mock import patch

from .models import Branch, Notes, Semseter, Subject, userinfo
from .views import InvalidGoogleCredential


class NotesApiWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user(
            username='study-student', password='StrongPass!234', email='student@example.test'
        )
        cls.subject = Subject.objects.create(subject_code='BCS302')
        cls.semester = Semseter.objects.create(number=3)
        cls.branch = Branch.objects.create(name='Computer Science')

    def setUp(self):
        self.client = APIClient()

    def pdf_file(self, filename='module-notes.pdf'):
        return SimpleUploadedFile(filename, b'%PDF-1.4\nVTUHub test document', content_type='application/pdf')

    def add_note(self, *, title, status='approved', semester=None, branch=None, views=0, downloads=0):
        return Notes.objects.create(
            title=title,
            subject_name='Data Structures',
            subject=self.subject,
            semseter=semester or self.semester,
            branch_name=branch or self.branch,
            description='Module 3 linked lists and stacks',
            file=self.pdf_file(),
            uploaded_by=self.student,
            status=status,
            view_count=views,
            download_count=downloads,
        )

    def authenticate(self):
        response = self.client.post('/api/token/', {
            'username': 'study-student', 'password': 'StrongPass!234'
        }, format='json')
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['access']}")
        return response.data

    def test_registration_and_jwt_login(self):
        with override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend', EMAIL_HOST_USER='noreply@gmail.com', DEFAULT_FROM_EMAIL='noreply@gmail.com'):
            response = self.client.post('/api/create/', {
                'username': 'new-student', 'email': 'new@gmail.com', 'password': 'LongEnough!567'
            }, format='json')
            self.assertEqual(response.status_code, 200, response.data)
            self.assertFalse(User.objects.filter(username='new-student').exists())
            self.assertEqual(len(mail.outbox), 1)
            otp = mail.outbox[0].body.split('is ')[1].split('.')[0]
            verified = self.client.post('/api/register/verify-otp/', {
                'email': 'new@gmail.com', 'otp': otp
            }, format='json')
            self.assertEqual(verified.status_code, 201, verified.data)
        login = self.client.post('/api/token/', {
            'username': 'new-student', 'password': 'LongEnough!567'
        }, format='json')
        self.assertEqual(login.status_code, 200)
        self.assertIn('access', login.data)
        self.assertIn('refresh', login.data)

    def test_upload_requires_jwt_and_stays_private_until_approved(self):
        payload = {
            'title': 'Module 3 Notes', 'subject': self.subject.id,
            'semseter': self.semester.id, 'branch_name': self.branch.id,
            'file': self.pdf_file(),
        }
        denied = self.client.post('/api/uploadNote/', {**payload, 'file': self.pdf_file()}, format='multipart')
        self.assertEqual(denied.status_code, 401)
        self.authenticate()
        uploaded = self.client.post('/api/uploadNote/', {**payload, 'file': self.pdf_file()}, format='multipart')
        self.assertEqual(uploaded.status_code, 201, uploaded.data)
        self.assertEqual(uploaded.data['status'], 'pending')
        self.assertEqual(self.client.get('/api/noteslist/').data, [])
        dashboard = self.client.get('/api/dashboard/')
        self.assertEqual(dashboard.status_code, 200)
        self.assertEqual(dashboard.data['notes'][0]['status'], 'pending')

    def test_search_filters_approved_notes_and_catalog_provides_filter_options(self):
        self.add_note(title='Linked Lists Module')
        self.add_note(title='Other semester', semester=Semseter.objects.create(number=4))
        response = self.client.get('/api/notes/search/', {
            'search': 'linked', 'semester': '3', 'branch': 'Computer Science'
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual([note['title'] for note in response.data], ['Linked Lists Module'])
        catalog = self.client.get('/api/catalog/')
        self.assertEqual(catalog.status_code, 200)
        self.assertEqual(catalog.data['subjects'][0]['subject_code'], 'BCS302')

    def test_preview_download_popularity_and_pending_note_protection(self):
        approved = self.add_note(title='Public PDF', views=7, downloads=2)
        pending = self.add_note(title='Hidden PDF', status='pending')
        preview = self.client.get(f'/api/notes/{approved.id}/open/')
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview['Content-Type'], 'application/pdf')
        self.assertEqual(self.client.get(f'/api/notes/{pending.id}/open/').status_code, 404)
        download = self.client.get(f'/api/download/{approved.id}/')
        self.assertEqual(download.status_code, 200)
        approved.refresh_from_db()
        self.assertEqual(approved.download_count, 3)
        self.assertEqual(self.client.get('/api/notes/popular/').data['notes'][0]['id'], approved.id)
        self.assertEqual(self.client.get('/api/notes/most-downloaded/').data['notes'][0]['id'], approved.id)

    def test_dashboard_is_private_and_note_mutations_require_ownership(self):
        note = self.add_note(title='My note')
        self.assertEqual(self.client.get('/api/dashboard/').status_code, 401)
        self.assertEqual(self.client.delete(f'/api/delete/{note.id}/').status_code, 401)
        self.authenticate()
        self.assertEqual(self.client.get('/api/dashboard/').data['student']['username'], 'study-student')


@override_settings(GOOGLE_CLIENT_ID='test-client-id.apps.googleusercontent.com')
class GoogleLoginTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.patcher = patch('store.views.verify_google_id_token')
        self.verify = self.patcher.start()
        self.addCleanup(self.patcher.stop)
        self.verify.return_value = {
            'email': 'google-student@example.test',
            'email_verified': True,
            'given_name': 'Google',
            'family_name': 'Student',
            'sub': 'google-user-123',
        }

    def sign_in(self):
        return self.client.post('/api/google-login/', {'credential': 'signed-id-token'}, format='json')

    def test_new_google_user_gets_profile_and_jwt_pair(self):
        response = self.sign_in()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['access'])
        self.assertTrue(response.data['refresh'])
        self.assertTrue(User.objects.filter(email='google-student@example.test').exists())
        profile = userinfo.objects.get(email='google-student@example.test')
        self.assertFalse(profile.username.has_usable_password())
        self.verify.assert_called_once()
        self.verify.assert_called_once_with('signed-id-token', 'test-client-id.apps.googleusercontent.com')

    def test_existing_email_account_is_reused_without_duplicate_user(self):
        existing = User.objects.create_user(username='existing-student', email='google-student@example.test', password='KnownPass!23')
        response = self.sign_in()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['username'], existing.username)
        self.assertEqual(User.objects.filter(email__iexact='google-student@example.test').count(), 1)
        self.assertTrue(userinfo.objects.filter(username=existing).exists())

    def test_bad_google_token_is_rejected(self):
        self.verify.side_effect = InvalidGoogleCredential('invalid token')
        response = self.sign_in()
        self.assertEqual(response.status_code, 401)
        self.assertEqual(User.objects.count(), 0)

    def test_unverified_email_is_rejected(self):
        self.verify.return_value['email_verified'] = False
        response = self.sign_in()
        self.assertEqual(response.status_code, 401)
        self.assertEqual(User.objects.count(), 0)

    def test_conflicting_user_and_profile_emails_are_rejected(self):
        User.objects.create_user(username='email-owner', email='google-student@example.test', password='KnownPass!23')
        other = User.objects.create_user(username='different-student', email='other@example.test', password='KnownPass!23')
        userinfo.objects.create(username=other, email='google-student@example.test', password='hashed-placeholder')
        response = self.sign_in()
        self.assertEqual(response.status_code, 409)
        self.assertEqual(User.objects.count(), 2)
