from unittest.mock import Mock, patch

import requests
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from .models import PendingRegistration

from .email_delivery import EmailDeliveryError, deliver_message


@override_settings(
    EMAIL_DELIVERY_PROVIDER='resend',
    RESEND_API_KEY='test-key',
    DEFAULT_FROM_EMAIL='VTUHub <mail@example.com>',
)
class ResendDeliveryTests(SimpleTestCase):
    @patch('store.email_delivery.requests.post')
    def test_accepted_message(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {'id': 'message-id'}
        deliver_message('Subject', 'Message', ['student@example.com'])
        args, kwargs = post.call_args
        self.assertEqual(args[0], 'https://api.resend.com/emails')
        self.assertEqual(kwargs['json']['to'], ['student@example.com'])
        self.assertEqual(kwargs['json']['from'], 'VTUHub <mail@example.com>')
        self.assertEqual(kwargs['timeout'], (3.05, 8))
        self.assertFalse(kwargs['allow_redirects'])

    @patch('store.email_delivery.requests.post')
    def test_rejection_is_failure(self, post):
        post.return_value = Mock(status_code=422)
        with self.assertRaises(EmailDeliveryError):
            deliver_message('Subject', 'Message', ['student@example.com'])

    @patch('store.email_delivery.requests.post', side_effect=requests.Timeout())
    def test_timeout_is_failure(self, post):
        with self.assertRaises(EmailDeliveryError):
            deliver_message('Subject', 'Message', ['student@example.com'])

    @patch('store.email_delivery.requests.post')
    def test_missing_message_id_is_failure(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {}
        with self.assertRaises(EmailDeliveryError):
            deliver_message('Subject', 'Message', ['student@example.com'])

    @override_settings(RESEND_API_KEY='')
    @patch('store.email_delivery.requests.post')
    def test_missing_configuration_does_not_send(self, post):
        with self.assertRaises(EmailDeliveryError):
            deliver_message('Subject', 'Message', ['student@example.com'])
        post.assert_not_called()


@override_settings(
    EMAIL_DELIVERY_PROVIDER='resend',
    RESEND_API_KEY='test-key',
    DEFAULT_FROM_EMAIL='mail@example.com',
)
class RegistrationDeliveryTests(TestCase):
    @patch('store.email_delivery.requests.post')
    def test_registration_submits_email(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {'id': 'message-id'}
        response = APIClient().post('/api/create/', {
            'username': 'delivery-student',
            'email': 'delivery-student@gmail.com',
            'password': 'LongEnough!567',
        }, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(PendingRegistration.objects.filter(email='delivery-student@gmail.com').exists())
        post.assert_called_once()

    @patch('store.email_delivery.requests.post')
    def test_rejected_email_rolls_back_registration(self, post):
        post.return_value = Mock(status_code=422)
        response = APIClient().post('/api/create/', {
            'username': 'failed-delivery',
            'email': 'failed-delivery@gmail.com',
            'password': 'LongEnough!567',
        }, format='json')
        self.assertEqual(response.status_code, 503)
        self.assertFalse(PendingRegistration.objects.filter(email='failed-delivery@gmail.com').exists())
        self.assertFalse(get_user_model().objects.filter(username='failed-delivery').exists())
