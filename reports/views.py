"""
REPORTS VIEWS
Pages for citizens and the public. Each view only gathers data and picks a template.
Business rules live in reports/services.py.
"""
import uuid
from decimal import Decimal, InvalidOperation

from django.shortcuts import get_object_or_404, redirect, render

from agencies.models import LocalGovernmentArea
from reports.models import Category, Report, ReportMedia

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


def report_create(request):
    """Show the report form and save a citizen's report."""
    if not request.user.is_authenticated:
        return redirect('/accounts/sign-in/?next=/report/')

    categories = Category.objects.all().order_by('name')
    areas = LocalGovernmentArea.objects.all().order_by('name')
    error = ''

    if request.method == 'POST':
        category_id = request.POST.get('category')
        category = Category.objects.filter(pk=category_id).first() if category_id else None
        area_id = request.POST.get('area')
        area = LocalGovernmentArea.objects.filter(pk=area_id).first() if area_id else None
        description = request.POST.get('description', '').strip()
        landmark = request.POST.get('landmark', '').strip()

        latitude = request.POST.get('latitude') or None
        longitude = request.POST.get('longitude') or None
        try:
            latitude = Decimal(latitude) if latitude else None
            longitude = Decimal(longitude) if longitude else None
        except (InvalidOperation, TypeError, ValueError):
            latitude = longitude = None
            error = 'The location is not valid. Try choosing it again.'

        if category is None:
            error = 'Choose what needs attention.'
        elif error:
            pass
        else:
            report = Report.objects.create(
                client_id=uuid.uuid4(),
                reporter=request.user,
                category=category,
                area=area,
                description=description,
                landmark=landmark,
                latitude=latitude,
                longitude=longitude,
            )
            photo = request.FILES.get('photo')
            if photo:
                ReportMedia.objects.create(report=report, image=photo, kind='report', uploaded_by=request.user)
            return redirect('report_detail', client_id=report.client_id)

    return render(request, 'citizen/report_create.html', {
        'page_title': 'Report a problem',
        'active_nav': 'report',
        'categories': categories,
        'areas': areas,
        'error': error,
        'show_back': True,
        'back_url': '/',
    })


def my_reports(request):
    """List reports belonging to the signed-in citizen."""
    if not request.user.is_authenticated:
        return redirect('/accounts/sign-in/?next=/my-reports/')
    reports = Report.objects.filter(reporter=request.user).order_by('-created_at')
    return render(request, 'citizen/my_reports.html', {
        'page_title': 'My reports',
        'active_nav': 'my_reports',
        'reports': reports,
        'show_back': True,
        'back_url': '/',
    })


def report_detail(request, client_id):
    """Show one report and its timeline. Merged reports follow their main report."""
    report = get_object_or_404(Report, client_id=client_id)
    if report.merged_into_id:
        report = report.merged_into
    return render(request, 'citizen/report_detail.html', {
        'page_title': f'Report {report.client_id}',
        'report': report,
        'show_back': True,
        'back_url': '/my-reports/',
    })
