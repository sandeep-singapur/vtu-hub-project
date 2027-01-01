import tempfile
from datetime import timedelta

import requests
from django.contrib.auth.models import User
from django.contrib.auth.hashers import check_password, make_password
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from unittest.mock import Mock, patch

from .models import Branch, Notes, PendingRegistration, Semseter, Subject, userinfo
from .views import InvalidGoogleCredential


class NotesApiWorkflowTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.media_directory = tempfile.TemporaryDirectory(prefix='vtuhub-tests-')
        cls.media_settings = override_settings(MEDIA_ROOT=cls.media_directory.name)
        cls.media_settings.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        try:
            super().tearDownClass()
        finally:
            cls.media_settings.disable()
            cls.media_directory.cleanup()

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
        with override_settings(
            RESEND_API_KEY='re_test_key',
            DEFAULT_FROM_EMAIL='VTUHub <noreply@example.test>',
        ), patch('store.views.requests.post', return_value=Mock(status_code=200)) as resend_post:
            response = self.client.post('/api/create/', {
                'username': 'new-student', 'email': 'new@gmail.com', 'password': 'LongEnough!567'
            }, format='json')
            self.assertEqual(response.status_code, 200, response.data)
            self.assertFalse(User.objects.filter(username='new-student').exists())
            resend_post.assert_called_once()
            request_kwargs = resend_post.call_args.kwargs
            self.assertEqual(request_kwargs['timeout'], 10)
            self.assertEqual(request_kwargs['headers']['Authorization'], 'Bearer re_test_key')
            self.assertEqual(request_kwargs['json']['from'], 'VTUHub <noreply@example.test>')
            self.assertEqual(request_kwargs['json']['to'], ['new@gmail.com'])
            self.assertIn('text', request_kwargs['json'])
            self.assertIn('html', request_kwargs['json'])
            otp = request_kwargs['json']['text'].split('is ')[1].split('.')[0]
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

    @override_settings(RESEND_API_KEY='re_test_key', DEFAULT_FROM_EMAIL='noreply@example.test')
    def test_registration_resend_rejection_returns_service_unavailable(self):
        with patch('store.views.requests.post', return_value=Mock(status_code=503)):
            with self.assertLogs('store.views', level='WARNING') as captured:
                response = self.client.post('/api/create/', {
                    'username': 'resend-failure-student',
                    'email': 'resend-failure@gmail.com',
                    'password': 'LongEnough!567',
                }, format='json')

        self.assertEqual(response.status_code, 503)
        self.assertNotIn('re_test_key', str(response.data) + str(captured.output))
        self.assertNotIn('resend-failure@gmail.com', str(captured.output))
        self.assertFalse(PendingRegistration.objects.filter(email='resend-failure@gmail.com').exists())

    @override_settings(RESEND_API_KEY='re_test_key', DEFAULT_FROM_EMAIL='noreply@example.test')
    def test_registration_resend_timeout_returns_service_unavailable(self):
        with patch('store.views.requests.post', side_effect=requests.exceptions.Timeout('request timed out')):
            with self.assertLogs('store.views', level='WARNING') as captured:
                response = self.client.post('/api/create/', {
                    'username': 'resend-timeout-student',
                    'email': 'resend-timeout@gmail.com',
                    'password': 'LongEnough!567',
                }, format='json')

        self.assertEqual(response.status_code, 503)
        self.assertNotIn('request timed out', str(captured.output))
        self.assertNotIn('re_test_key', str(response.data) + str(captured.output))
        self.assertFalse(PendingRegistration.objects.filter(email='resend-timeout@gmail.com').exists())

    @override_settings(RESEND_API_KEY='re_test_key', DEFAULT_FROM_EMAIL='noreply@example.test')
    def test_registration_accepts_username_with_spaces(self):
        with patch('store.views.requests.post', return_value=Mock(status_code=200)):
            response = self.client.post('/api/create/', {
                'username': 'study helper',
                'email': 'study-helper@gmail.com',
                'password': 'LongEnough!567',
            }, format='json')

        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(PendingRegistration.objects.filter(
            username='study helper',
            email='study-helper@gmail.com',
        ).exists())

    def create_pending_registration(self, *, username='otp-student', email='otp-student@gmail.com', otp='123456', attempts=0, expires_at=None, resend_at=None):
        now = timezone.now()
        return PendingRegistration.objects.create(
            username=username,
            email=email,
            password_hash=make_password('LongEnough!567'),
            otp_hash=make_password(otp),
            otp_expires_at=expires_at or now + timedelta(minutes=5),
            resend_available_at=resend_at or now + timedelta(seconds=60),
            attempts=attempts,
        )

    def test_registration_rejects_invalid_and_duplicate_emails(self):
        invalid = self.client.post('/api/create/', {
            'username': 'invalid-email-user', 'email': 'not-an-email', 'password': 'LongEnough!567'
        }, format='json')
        self.assertEqual(invalid.status_code, 400)

        User.objects.create_user(username='email-owner', email='duplicate@gmail.com', password='LongEnough!567')
        duplicate = self.client.post('/api/create/', {
            'username': 'duplicate-email-user', 'email': 'duplicate@gmail.com', 'password': 'LongEnough!567'
        }, format='json')
        self.assertEqual(duplicate.status_code, 400)
        self.assertFalse(PendingRegistration.objects.filter(email='duplicate@gmail.com').exists())

    @override_settings(RESEND_API_KEY='re_test_key', DEFAULT_FROM_EMAIL='noreply@example.test')
    def test_expired_pending_registration_does_not_block_username_reuse(self):
        self.create_pending_registration(
            username='reusable-student',
            email='old-registration@gmail.com',
            expires_at=timezone.now() - timedelta(seconds=1),
        )

        with patch('store.views.requests.post', return_value=Mock(status_code=200)):
            response = self.client.post('/api/create/', {
                'username': 'reusable-student',
                'email': 'new-registration@gmail.com',
                'password': 'LongEnough!567',
            }, format='json')

        self.assertEqual(response.status_code, 200, response.data)
        self.assertFalse(PendingRegistration.objects.filter(email='old-registration@gmail.com').exists())
        self.assertTrue(PendingRegistration.objects.filter(email='new-registration@gmail.com').exists())

    @override_settings(RESEND_API_KEY='', DEFAULT_FROM_EMAIL='noreply@example.test')
    def test_missing_resend_configuration_returns_safe_503(self):
        response = self.client.post('/api/create/', {
            'username': 'missing-resend-user', 'email': 'missing-resend@gmail.com', 'password': 'LongEnough!567'
        }, format='json')

        self.assertEqual(response.status_code, 503)
        self.assertIn('not configured', response.data['detail'])
        self.assertNotIn('re_test_key', str(response.data))
        self.assertFalse(PendingRegistration.objects.filter(email='missing-resend@gmail.com').exists())

    def test_incorrect_expired_attempt_limited_and_used_codes_are_rejected(self):
        pending = self.create_pending_registration()
        incorrect = self.client.post('/api/register/verify-otp/', {
            'email': pending.email, 'otp': '000000'
        }, format='json')
        self.assertEqual(incorrect.status_code, 400)
        pending.refresh_from_db()
        self.assertEqual(pending.attempts, 1)

        expired = self.create_pending_registration(
            username='expired-student', email='expired-student@gmail.com',
            expires_at=timezone.now() - timedelta(seconds=1),
        )
        expired_response = self.client.post('/api/register/verify-otp/', {
            'email': expired.email, 'otp': '123456'
        }, format='json')
        self.assertEqual(expired_response.status_code, 410)

        locked = self.create_pending_registration(
            username='locked-student', email='locked-student@gmail.com', attempts=5,
        )
        locked_response = self.client.post('/api/register/verify-otp/', {
            'email': locked.email, 'otp': '123456'
        }, format='json')
        self.assertEqual(locked_response.status_code, 429)

        valid = self.client.post('/api/register/verify-otp/', {
            'email': pending.email, 'otp': '123456'
        }, format='json')
        self.assertEqual(valid.status_code, 201)
        reused = self.client.post('/api/register/verify-otp/', {
            'email': pending.email, 'otp': '123456'
        }, format='json')
        self.assertEqual(reused.status_code, 400)
        self.assertFalse(PendingRegistration.objects.filter(email=pending.email).exists())

    @override_settings(RESEND_API_KEY='re_test_key', DEFAULT_FROM_EMAIL='noreply@example.test')
    def test_resend_sends_new_code_and_enforces_cooldown(self):
        pending = self.create_pending_registration(
            username='resend-student', email='resend-student@gmail.com',
            resend_at=timezone.now() - timedelta(seconds=1),
        )
        with patch('store.views.requests.post', return_value=Mock(status_code=200)) as resend_post:
            response = self.client.post('/api/register/resend-otp/', {'email': pending.email}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        resend_post.assert_called_once()
        resent_otp = resend_post.call_args.kwargs['json']['text'].split('is ')[1].split('.')[0]
        pending.refresh_from_db()
        self.assertTrue(check_password(resent_otp, pending.otp_hash))
        self.assertNotEqual(resent_otp, '123456')

        cooldown = self.client.post('/api/register/resend-otp/', {'email': pending.email}, format='json')
        self.assertEqual(cooldown.status_code, 429)

        old_code = self.client.post('/api/register/verify-otp/', {'email': pending.email, 'otp': '123456'}, format='json')
        self.assertEqual(old_code.status_code, 400)
        new_code = self.client.post('/api/register/verify-otp/', {'email': pending.email, 'otp': resent_otp}, format='json')
        self.assertEqual(new_code.status_code, 201)

    @override_settings(RESEND_API_KEY='re_test_key', DEFAULT_FROM_EMAIL='noreply@example.test')
    def test_resend_request_failure_keeps_current_code_valid(self):
        pending = self.create_pending_registration(
            username='resend-failure-student', email='resend-failure@gmail.com',
            resend_at=timezone.now() - timedelta(seconds=1),
        )
        with patch('store.views.requests.post', side_effect=requests.exceptions.ConnectionError('connection failed')):
            with self.assertLogs('store.views', level='WARNING'):
                response = self.client.post('/api/register/resend-otp/', {'email': pending.email}, format='json')

        self.assertEqual(response.status_code, 503)
        pending.refresh_from_db()
        self.assertTrue(check_password('123456', pending.otp_hash))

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

    def test_missing_or_placeholder_client_id_returns_configuration_error(self):
        for client_id in ('', 'your-google-client-id.apps.googleusercontent.com'):
            with self.subTest(client_id=client_id), override_settings(GOOGLE_CLIENT_ID=client_id):
                response = self.sign_in()
                self.assertEqual(response.status_code, 503)

        self.verify.assert_not_called()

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
