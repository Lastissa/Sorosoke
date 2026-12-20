"""Small account views used by the citizen reporting flow."""

from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core import signing
from django.db import transaction
from django.urls import reverse
from django.conf import settings
from django.utils import timezone

from accounts.models import User
from SERVICE_INTERNAL.email import send_activation_email, send_password_reset_email
from SERVICE_INTERNAL.abstract import info_logger, is_rate_limited


ACTIVATION_SALT = 'sorosoke.account.activation'
PASSWORD_RESET_SALT = 'sorosoke.password.reset'


def _absolute_url(request, name, *args):
    """Build an absolute URL for email links."""
    return request.build_absolute_uri(reverse(name, args=args))


def _send_activation_link(request, user, no_async=False):
    """Send a fresh, expiring account-confirmation link."""
    token = signing.dumps({'user_id': user.pk}, salt=ACTIVATION_SALT)
    return send_activation_email(
        user,
        _absolute_url(request, 'activate_account', token),
        no_async=no_async,
    )


def sign_in(request):
    """Sign in an existing citizen and return them to the page they requested."""
    if request.user.is_authenticated:
        return redirect('/my-reports/')
    error = ''
    if request.method == 'POST':
        user = authenticate(
            request,
            # Accounts are stored lowercase, so signing in must use the same
            # normalized value regardless of how someone capitalizes email.
            username=request.POST.get('email', '').strip().lower(),
            password=request.POST.get('password', ''),
        )
        
        if user is not None:
            if not user.email_verified:
                error = 'Confirm your email before signing in.'
                if request.headers.get('HX-Request') == 'true':
                    http_response = HttpResponse('')
                    http_response['HX-Trigger'] = '{"sorosoke-toast":{"type":"error","message":"Confirm your email before signing in."}}'
                    http_response['X-Sorosoke-Unverified-Email'] = user.email
                    return http_response
                return render(request, 'accounts/sign_in.html', {
                    'error': error,
                    'next': request.POST.get('next') or '/report/',
                    'unverified_email': user.email,
                })
            login(request, user)
            if request.headers.get('HX-Request') == 'true':
                response = HttpResponse('')
                response['HX-Redirect'] = request.POST.get('next') or '/report/'
                response['HX-Trigger'] = '{"sorosoke-toast":{"type":"success","message":"Signed in."}}'
                return response
            return redirect(request.POST.get('next') or '/report/')
        error = 'Email or password is not correct'
        if request.headers.get('HX-Request') == 'true':
            http_response = HttpResponse('')
            http_response['HX-Trigger'] = '{"sorosoke-toast":{"type":"error","message":"Email or password is not correct"}}'
            return http_response
    return render(request, 'accounts/sign_in.html', {
        'error': error,
        'next': request.GET.get('next', '/report/'),
    })


def sign_up(request):
    """Create a citizen account. Email confirmation is built later."""
    if request.user.is_authenticated:
        return redirect('/my-reports/')
    error = ''
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        full_name = request.POST.get('full_name', '').strip()
        password = request.POST.get('password', '')
        password_again = request.POST.get('password_again', '')
        if password != password_again:
            error = 'The two passwords do not match.'
        elif User.objects.filter(email=email).exists():
            error = 'An account already exists with this email.'
        elif not email or not full_name or not password:
            error = 'Complete every field.'
        else:
            try:
                # Do not leave someone with a new account but no confirmation
                # email. The account commits only after mail dispatch succeeds.
                with transaction.atomic():
                    user = User.objects.create_user(email=email, full_name=full_name, password=password)
                    if not _send_activation_link(request, user, no_async=True):
                        info_logger.warning('Failed to send activation email to %s', email)
            except Exception:
                error = 'We could not create your account right now. Please try again.'
            else:
                if request.headers.get('HX-Request') == 'true':
                    response = HttpResponse('')
                    response['HX-Redirect'] = '/accounts/sign-in/?check_email=true'
                    response['HX-Trigger'] = '{"sorosoke-toast":{"type":"success","message":"Account created. Your verification email has been sent."}}'
                    return response
                return redirect('/accounts/sign-in/?check_email=true')
        if request.headers.get('HX-Request') == 'true':
            http_response = HttpResponse('')
            http_response['HX-Trigger'] = '{"sorosoke-toast":{"type":"error","message":"' + error.replace('"', '\\"') + '"}}'
            return http_response
    return render(request, 'accounts/sign_up.html', {
        'error': error,
        'next': request.GET.get('next', '/report/'),
    })


def resend_activation(request):
    """Resend confirmation mail without disclosing account existence or state."""
    message = 'If this address needs confirmation, a new link has been sent.'
    if request.method != 'POST':
        return JsonResponse({'message': message}, status=405)

    _, limited = is_rate_limited(
        request,
        timeout_window=15 * 60,
        max_requests=3,
        reset_timeout=True,
        scope='activation-resend',
    )
    if limited:
        return JsonResponse({'message': message})

    email = request.POST.get('email', '').strip().lower()
    user = User.objects.filter(email=email, email_verified=False).first()
    if user:
        _send_activation_link(request, user)
    return JsonResponse({'message': message})


def sign_out(request):
    """End the session. Sign-out is deliberately POST-only."""
    if request.method == 'POST':
        logout(request)
    return redirect('/')


def activate_account(request, token):
    """Activate an account through a signed, expiring one-time link."""
    try:
        payload = signing.loads(token, salt=ACTIVATION_SALT, max_age=60 * 60 * 24)
        user = User.objects.get(pk=payload['user_id'])
    except (signing.BadSignature, User.DoesNotExist, KeyError):
        return render(request, 'accounts/activation.html', {'valid': False})
    if user.email_verified:
        return render(request, 'accounts/activation.html', {'valid': True, 'already_verified': True})
    user.email_verified = True
    user.save(update_fields=['email_verified'])
    return render(request, 'accounts/activation.html', {'valid': True})


def password_reset_request(request):
    """Send a signed password reset link."""
    sent = False
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        user = User.objects.filter(email=email).first()
        sent = True
        if user:
            token = signing.dumps(
                {'user_id': user.pk, 'password': user.password},
                salt=PASSWORD_RESET_SALT,
            )
            reset_url = _absolute_url(request, 'password_reset_confirm', token)
            send_password_reset_email(user, reset_url)
    return render(request, 'accounts/password_reset_request.html', {'sent': sent})


def password_reset_confirm(request, token):
    """Confirm and apply a password reset."""
    try:
        payload = signing.loads(token, salt=PASSWORD_RESET_SALT, max_age=60 * 60)
        user = User.objects.get(pk=payload['user_id'])
        if payload.get('password') != user.password:
            raise signing.BadSignature('Password reset link is no longer valid.')
    except (signing.BadSignature, User.DoesNotExist, KeyError):
        return render(request, 'accounts/password_reset_confirm.html', {'valid': False})

    error = ''
    if request.method == 'POST':
        password = request.POST.get('password', '')
        password_again = request.POST.get('password_again', '')
        if password != password_again:
            error = 'The two passwords do not match.'
        else:
            try:
                validate_password(password, user)
            except ValidationError as exc:
                error = ' '.join(exc.messages)
            else:
                user.set_password(password)
                user.save(update_fields=['password'])
                return render(request, 'accounts/password_reset_confirm.html', {'valid': True, 'complete': True})
    return render(request, 'accounts/password_reset_confirm.html', {'valid': True, 'error': error})


def profile(request):
    """Show and update the signed-in citizen profile."""
    if not request.user.is_authenticated:
        return redirect('/accounts/sign-in/?next=/accounts/profile/')

    message = ''
    error = ''
    if request.method == 'POST':
        action = request.POST.get('action', 'update')
        if action == 'remove_photo':
            if request.user.profile_image:
                request.user.profile_image.delete(save=False)
                request.user.profile_image = None
                request.user.save(update_fields=['profile_image'])
            message = 'Profile photo removed.'
        elif action == 'password':
            old_password = request.POST.get('old_password', '')
            new_password = request.POST.get('new_password', '')
            if not request.user.check_password(old_password):
                error = 'The current password is not correct.'
            else:
                try:
                    validate_password(new_password, request.user)
                except ValidationError as exc:
                    error = ' '.join(exc.messages)
                else:
                    request.user.set_password(new_password)
                    request.user.save(update_fields=['password'])
                    update_session_auth_hash(request, request.user)
                    message = 'Password updated.'
        else:
            full_name = request.POST.get('full_name', '').strip()
            if not full_name:
                error = 'Full name is required.'
            else:
                request.user.full_name = full_name
                if request.FILES.get('profile_image'):
                    request.user.profile_image = request.FILES['profile_image']
                request.user.save()
                message = 'Profile updated.'

    if request.headers.get('HX-Request') == 'true':
        response = render_to_string('accounts/profile.html', {
            'profile_message': message,
            'profile_error': error,
        }, request=request)
        return HttpResponse(response)
    return render(request, 'accounts/profile.html', {
        'profile_message': message,
        'profile_error': error,
        'active_nav': 'profile',
    })
