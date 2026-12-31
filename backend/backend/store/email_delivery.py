"""Email delivery through Resend or the configured Django email backend."""
import requests
from django.conf import settings
from django.core.mail import send_mail


class EmailDeliveryError(Exception):
    """The provider did not accept the message."""


def email_delivery_configured():
    if settings.EMAIL_DELIVERY_PROVIDER == 'resend':
        return bool(settings.RESEND_API_KEY.strip() and settings.DEFAULT_FROM_EMAIL.strip())
    if settings.EMAIL_DELIVERY_PROVIDER == 'django':
        if settings.EMAIL_BACKEND == 'django.core.mail.backends.smtp.EmailBackend':
            return bool(settings.EMAIL_HOST and settings.EMAIL_HOST_USER and settings.EMAIL_HOST_PASSWORD)
        return bool(settings.DEFAULT_FROM_EMAIL or settings.EMAIL_HOST_USER)
    return False


def deliver_message(subject, message, recipients):
    if not email_delivery_configured():
        raise EmailDeliveryError('Email delivery is not configured.')

    if settings.EMAIL_DELIVERY_PROVIDER == 'django':
        try:
            accepted = send_mail(
                subject, message, settings.DEFAULT_FROM_EMAIL or settings.EMAIL_HOST_USER, recipients,
                fail_silently=False,
            )
        except Exception:
            raise EmailDeliveryError('Django email delivery failed.') from None
        if not accepted:
            raise EmailDeliveryError('Django email delivery was not accepted.')
        return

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
