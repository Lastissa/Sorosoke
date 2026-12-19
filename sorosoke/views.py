"""Project-level error views."""

from django.shortcuts import render


def page_not_found(request, exception):
    """Render one clear 404 page instead of Django's technical default."""
    return render(request, '404.html', status=404)
