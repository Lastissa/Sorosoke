"""Small account views used by the citizen reporting flow."""

from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from accounts.models import User


def sign_in(request):
    """Sign in an existing citizen and return them to the page they requested."""
    if request.user.is_authenticated:
        return redirect('/my-reports/')
    error = ''
    if request.method == 'POST':
        user = authenticate(
            request,
            username=request.POST.get('email', '').strip(),
            password=request.POST.get('password', ''),
        )
        if user is not None:
            login(request, user)
            if request.headers.get('HX-Request') == 'true':
                response = HttpResponse('')
                response['HX-Redirect'] = request.POST.get('next') or '/report/'
                response['HX-Trigger'] = '{"sorosoke-toast":{"type":"success","message":"Signed in."}}'
                return response
            return redirect(request.POST.get('next') or '/report/')
        error = 'Email or password is not correct'
        if request.headers.get('HX-Request') == 'true':
            response = render_to_string('partials/auth_error.html', {'error': error})
            http_response = HttpResponse(response)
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
            user = User.objects.create_user(email=email, full_name=full_name, password=password)
            login(request, user)
            if request.headers.get('HX-Request') == 'true':
                response = HttpResponse('')
                response['HX-Redirect'] = request.POST.get('next') or '/report/'
                response['HX-Trigger'] = '{"sorosoke-toast":{"type":"success","message":"Account created."}}'
                return response
            return redirect(request.POST.get('next') or '/report/')
        if request.headers.get('HX-Request') == 'true':
            response = render_to_string('partials/auth_error.html', {'error': error})
            http_response = HttpResponse(response)
            http_response['HX-Trigger'] = '{"sorosoke-toast":{"type":"error","message":"' + error.replace('"', '\\"') + '"}}'
            return http_response
    return render(request, 'accounts/sign_up.html', {
        'error': error,
        'next': request.GET.get('next', '/report/'),
    })


def sign_out(request):
    """End the session. Sign-out is deliberately POST-only."""
    if request.method == 'POST':
        logout(request)
    return redirect('/')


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
