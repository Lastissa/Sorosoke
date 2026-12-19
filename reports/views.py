"""
REPORTS VIEWS
Pages for citizens and the public. Each view only gathers data and picks a template.
Business rules live in reports/services.py.
"""
import uuid
import hashlib
from decimal import Decimal, InvalidOperation
from django.db.models import Avg, Count, Q
from django.db import transaction
from django.utils import timezone

from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.contrib.staticfiles.finders import find
from django.http import FileResponse

from agencies.models import LocalGovernmentArea
from reports.models import Category, Report, ReportMedia, SecureCaseLink
from reports.triage import start_triage
from SERVICE_INTERNAL.email import send_report_created_email

# How many fixed problems the landing page shows.
LANDING_FIXED_LIMIT = 3


def service_worker(request):
    """Serve the root-scoped service worker with its required response type."""
    path = find('sw.js')
    if not path:
        return HttpResponse(status=404)
    response = FileResponse(open(path, 'rb'), content_type='application/javascript')
    response['Service-Worker-Allowed'] = '/'
    response['Cache-Control'] = 'no-cache'
    return response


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
    community_feed = (
        Report.objects.filter(merged_into__isnull=True)
        .select_related('category', 'area')
        .prefetch_related('media')
        .order_by('-created_at')[:9]
    )
    feed = []
    for community_report in community_feed:
        photo = next(
            (media for media in community_report.media.all() if media.kind == 'report'),
            None,
        )
        feed.append({
            'client_id': community_report.client_id,
            'category': community_report.category.name if community_report.category else 'Community problem',
            'landmark': community_report.landmark,
            'area': community_report.area.name if community_report.area else '',
            'status': community_report.status,
            'status_label': community_report.get_status_display(),
            'created_at': community_report.created_at,
            'photo_url': photo.image.url if photo else '',
        })
    return render(request, 'public/landing.html', {
        'page_title': 'SOROSOKE: report a problem in Kwara State',
        'active_nav': 'home',
        'recent_fixed': get_recent_fixed_reports(),
        'community_feed': feed,
    })


def report_create(request):
    """Show the report form and save a citizen's report."""
    if not request.user.is_authenticated:
        return redirect('/accounts/sign-in/?next=/report/')
    if not request.user.email_verified:
        return redirect('/accounts/sign-in/?next=/report/&verify_email=true')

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
            send_report_created_email(request.user, report)
            transaction.on_commit(lambda report_id=report.pk: start_triage(report_id))
            if request.headers.get('HX-Request') == 'true':
                response = HttpResponse('')
                response['HX-Redirect'] = f'/report/{report.client_id}/'
                response['HX-Trigger'] = '{"sorosoke-toast":{"type":"success","message":"Report sent."}}'
                return response
            return redirect('report_detail', client_id=report.client_id)

    if error and request.headers.get('HX-Request') == 'true':
        return HttpResponse(
            render_to_string('partials/report_error.html', {'error': error}),
            status=422,
        )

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
    reports = Report.objects.filter(reporter=request.user).select_related('category').prefetch_related('media').order_by('-created_at')
    filter_name = request.GET.get('filter', 'all')
    if filter_name == 'open':
        reports = reports.exclude(status__in=[Report.Status.RESOLVED, Report.Status.CLOSED])
    elif filter_name == 'fixed':
        reports = reports.filter(status__in=[Report.Status.RESOLVED, Report.Status.CLOSED])

    context = {
        'page_title': 'My reports',
        'active_nav': 'my_reports',
        'reports': reports,
        'filter_name': filter_name,
        'show_back': True,
        'back_url': '/',
    }
    if request.headers.get('HX-Request') == 'true':
        return render(request, 'partials/my_reports_list.html', context)
    return render(request, 'citizen/my_reports.html', context)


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


def public_dashboard(request):
    """Show public report totals and real agency performance."""
    reports = Report.objects.filter(merged_into__isnull=True)
    category_id = request.GET.get('category')
    area_id = request.GET.get('area')
    if category_id:
        reports = reports.filter(category_id=category_id)
    if area_id:
        reports = reports.filter(area_id=area_id)

    resolved = reports.filter(status__in=[Report.Status.RESOLVED, Report.Status.CLOSED])
    agencies = reports.values('agency__name').annotate(
        open_cases=Count(
            'pk',
            filter=~Q(status__in=[Report.Status.RESOLVED, Report.Status.CLOSED, Report.Status.REJECTED]),
        ),
        resolved_cases=Count(
            'pk',
            filter=Q(status__in=[Report.Status.RESOLVED, Report.Status.CLOSED]),
        ),
    ).exclude(agency__isnull=True).order_by('-open_cases')

    closed = resolved.exclude(closed_at__isnull=True)
    average_days = None
    if closed.exists():
        total_seconds = sum((r.closed_at - r.created_at).total_seconds() for r in closed[:500])
        average_days = round(total_seconds / max(closed[:500].count(), 1) / 86400, 1)

    return render(request, 'public/dashboard.html', {
        'page_title': 'Public report dashboard',
        'active_nav': 'public',
        'total_reports': reports.count(),
        'open_reports': reports.exclude(status__in=[Report.Status.RESOLVED, Report.Status.CLOSED]).count(),
        'resolved_reports': resolved.count(),
        'average_days': average_days,
        'agencies': agencies,
        'latest_reports': reports.select_related('category', 'area').order_by('-created_at')[:12],
        'categories': Category.objects.all().order_by('name'),
        'areas': LocalGovernmentArea.objects.all().order_by('name'),
    })


def secure_case(request, token):
    """Open only the report linked to a secure token hash."""
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    link = get_object_or_404(SecureCaseLink, token_hash=token_hash)
    if link.expires_at <= timezone.now():
        return render(request, 'secure/expired.html', {'link': link}, status=410)
    if link.agency.status == 'suspended':
        return render(request, 'secure/expired.html', {'link': link}, status=403)
    if link.report.agency_id != link.agency_id:
        return render(request, 'secure/expired.html', {'link': link}, status=404)
    return render(request, 'secure/case.html', {'report': link.report, 'link': link})
