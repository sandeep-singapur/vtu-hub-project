"""Email delivery through the Resend HTTP API."""
import requests
from django.conf import settings


class EmailDeliveryError(Exception):
    """The provider did not accept the message."""


def email_delivery_configured():
    return bool(settings.RESEND_API_KEY.strip() and settings.DEFAULT_FROM_EMAIL.strip())


def deliver_message(subject, message, recipients):
    if not email_delivery_configured():
        raise EmailDeliveryError('Resend email delivery is not configured.')

    try:
        response = requests.post(
            'https://api.resend.com/emails',
            headers={'Authorization': f'Bearer {settings.RESEND_API_KEY}'},
            json={
                'from': settings.DEFAULT_FROM_EMAIL,
                'to': list(recipients),
                'subject': subject,
                'text': message,
            },
            timeout=(3.05, 8),
            allow_redirects=False,
        )
        if not 200 <= response.status_code < 300:
            raise EmailDeliveryError(f'Resend returned HTTP {response.status_code}.')
        payload = response.json()
        if not isinstance(payload, dict) or not payload.get('id'):
            raise EmailDeliveryError('Resend did not return a message ID.')
    except (requests.RequestException, ValueError):
        # Provider errors may contain request data. Do not include them in logs.
        raise EmailDeliveryError('Resend request failed.') from None
