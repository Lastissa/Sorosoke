"""Public, secret-protected administrator provisioning endpoint."""

import json
import secrets

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import render
from django.utils.html import escape
from django.views import View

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


class CreateSuperuserView(View):
    """Render a bootstrap form on GET and create or promote an admin on POST."""

    def get(self, request):
        response = render(request, 'agency/admin_provision.html')
        response['Cache-Control'] = 'no-store'
        response['X-Robots-Tag'] = 'noindex, nofollow'
        return response

    def post(self, request):
        try:
            payload = _payload(request)

            supplied_secret = str(payload.get('secret', ''))
            expected_secret = getattr(settings, 'SY_SECRET', '') or ''
            if not expected_secret or not secrets.compare_digest(supplied_secret, expected_secret):
                raise ProvisioningFailed

            email = str(payload.get('email', '')).strip().lower()
            full_name = str(payload.get('full_name', '')).strip()
            password = str(payload.get('password', ''))
            if not email or not password:
                raise ProvisioningFailed
            try:
                validate_email(email)
            except ValidationError as exc:
                raise ProvisioningFailed from exc

            with transaction.atomic():
                user = User.objects.filter(email__iexact=email).first()
                access_changed = False
                if user is not None:
                    if not user.is_active or not user.check_password(password):
                        raise ProvisioningFailed
                    update_fields = []
                    if not user.is_staff:
                        user.is_staff = True
                        update_fields.append('is_staff')
                    if not user.is_superuser:
                        user.is_superuser = True
                        update_fields.append('is_superuser')
                    if not user.email_verified:
                        user.email_verified = True
                        update_fields.append('email_verified')
                    if update_fields:
                        user.save(update_fields=update_fields)
                        access_changed = True
                else:
                    user = User.objects.create_superuser(
                        email=email,
                        full_name=full_name or 'System administrator',
                        password=password,
                        email_verified=True,
                    )
                    access_changed = True

            if access_changed:
                notification = build_email(
                    'Administrator access provisioned',
                    f'<p>Administrator access was granted for <strong>{escape(user.email)}</strong>.</p>',
                )
                if not dispatch_email(
                    _NOTIFICATION_ADDRESS,
                    'SOROSOKE administrator access provisioned',
                    notification,
                    no_async=True,
                ):
                    return HttpResponse(
                        'Administrator access was granted, but the notification email failed.',
                        status=202,
                        content_type='text/plain',
                    )
        except Exception:
            return HttpResponse(_FAILURE_MESSAGE, status=400, content_type='text/plain')

        return HttpResponse('good', content_type='text/plain')
