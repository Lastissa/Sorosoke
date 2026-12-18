"""Small account views used by the citizen reporting flow."""

from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.template.loader import render_to_string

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
