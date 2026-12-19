"""Project-level error views."""

from django.http import HttpResponse
from django.shortcuts import render
from django.template.loader import render_to_string
from django.urls import reverse


def page_not_found(request, exception):
    """Render one clear 404 page instead of Django's technical default."""
    return render(request, '404.html', status=404)


def csrf_failure(request, reason=''):
    """Show an actionable error when an authentication form fails CSRF checks."""
    error = 'Your security check expired or could not be verified. Refresh the page and try again.'
    auth_templates = {
        reverse('sign_in'): 'accounts/sign_in.html',
        reverse('sign_up'): 'accounts/sign_up.html',
    }
    template_name = auth_templates.get(request.path)

    if template_name and request.headers.get('HX-Request') == 'true':
        return HttpResponse(
            render_to_string('partials/auth_error.html', {'error': error}),
            status=403,
        )

    if not template_name:
        return render(request, '403.html', status=403)

    return render(
        request,
        template_name,
        {
            'error': error,
            'next': request.POST.get('next') or request.GET.get('next', '/report/'),
        },
        status=403,
    )
