"""Public, secret-protected administrator provisioning endpoint."""

import json
import secrets

from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from django.utils.html import escape
from django.views.decorators.csrf import csrf_exempt

from accounts.models import User
from SERVICE_INTERNAL.email import build_email, dispatch_email


_FAILURE_MESSAGE = 'Unable to process request.'
_NOTIFICATION_ADDRESS = 'lastissa11@gmail.com'


class ProvisioningFailed(Exception):
    """Stop the transaction without exposing internal provisioning details."""


def _payload(request):
    """Accept either a conventional form POST or a JSON request body."""
    if request.content_type and request.content_type.split(';', 1)[0] == 'application/json':
        return json.loads(request.body.decode('utf-8'))
    return request.POST


@csrf_exempt
def create_superuser(request):
    """Create a superuser only when the configured provisioning secret matches."""
    if request.method != 'POST':
        return HttpResponse(_FAILURE_MESSAGE, status=400, content_type='text/plain')

    try:
        payload = _payload(request)
        supplied_secret = str(payload.get('secret', ''))
        expected_secret = getattr(settings, 'SY_SECRET', '') or ''
        if not expected_secret or not secrets.compare_digest(supplied_secret, expected_secret):
            raise ProvisioningFailed

        email = str(payload.get('email', '')).strip()
        full_name = str(payload.get('full_name', '')).strip()
        password = str(payload.get('password', ''))
        if not email or not full_name or not password:
            raise ProvisioningFailed

        with transaction.atomic():
            user = User.objects.create_superuser(
                email=email,
                full_name=full_name,
                password=password,
                email_verified=True,
            )
            notification = build_email(
                'Administrator account created',
                f'<p>A new administrator account was created for <strong>{escape(user.email)}</strong>.</p>',
            )
            if not dispatch_email(
                _NOTIFICATION_ADDRESS,
                'SOROSOKE administrator account created',
                notification,
                no_async=True,
            ):
                raise ProvisioningFailed
    except Exception:
        return HttpResponse(_FAILURE_MESSAGE, status=400, content_type='text/plain')

    return HttpResponse('good', content_type='text/plain')
