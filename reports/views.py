"""
REPORTS VIEWS
Pages for citizens and the public. Each view only gathers data and picks a template.
Business rules live in reports/services.py.
"""
from django.shortcuts import render

from reports.models import Report

# How many fixed problems the landing page shows.
LANDING_FIXED_LIMIT = 3


def get_recent_fixed_reports(limit=LANDING_FIXED_LIMIT):
    """Return the latest fixed reports as plain dictionaries for the landing page.

    Only real reports are used. Merged duplicates are skipped so a problem
    appears once. An empty list means the landing page hides the whole section.
    """
    reports = (
        Report.objects.filter(
            status__in=[Report.Status.RESOLVED, Report.Status.CLOSED],
            merged_into__isnull=True,
        )
        .select_related('category')
        .prefetch_related('media')
        .order_by('-updated_at')[:limit]
    )

    fixed = []
    for report in reports:
        # First photo the citizen sent. Evidence photos from the agency are not used here.
        photo = next((m for m in report.media.all() if m.kind == 'report'), None)
        fixed.append({
            'client_id': report.client_id,
            'category': report.category.name if report.category else 'Problem',
            'landmark': report.landmark,
            'fixed_on': report.updated_at,
            'photo_url': photo.image.url if photo else '',
        })
    return fixed


def landing(request):
    """Show the landing page. Everyone can open it, signed in or not."""
    return render(request, 'public/landing.html', {
        'page_title': 'SOROSOKE: report a problem in Kwara State',
        'active_nav': 'home',
        'recent_fixed': get_recent_fixed_reports(),
    })
