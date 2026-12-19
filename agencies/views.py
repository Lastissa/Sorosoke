"""Agency portal views."""

from django.db.models import Count, Q
from django.shortcuts import redirect, render

from agencies.models import Agency
from reports.models import Report


def available_agencies(request):
    """Show agencies citizens can send reports to."""
    agencies = Agency.objects.exclude(status='suspended').order_by('name')
    return render(request, 'agency/available.html', {'agencies': agencies})


def _staff_agency(request):
    """Return the signed-in user's agency or None."""
    if not request.user.is_authenticated:
        return None
    return getattr(getattr(request.user, 'agency_staff', None), 'agency', None)


def case_queue(request):
    agency = _staff_agency(request)
    if agency is None:
        return redirect('/accounts/sign-in/?next=/agency/cases/')
    reports = Report.objects.filter(agency=agency).select_related('category').order_by('-created_at')
    return render(request, 'agency/cases.html', {'agency': agency, 'reports': reports, 'active_nav': 'cases'})


def case_detail(request, client_id):
    agency = _staff_agency(request)
    if agency is None:
        return redirect('/accounts/sign-in/?next=/agency/cases/')
    report = Report.objects.filter(agency=agency, client_id=client_id).first()
    if report is None:
        return render(request, 'agency/case_detail.html', {'agency': agency, 'report': None}, status=404)
    return render(request, 'agency/case_detail.html', {'agency': agency, 'report': report, 'active_nav': 'cases'})


def alerts(request):
    agency = _staff_agency(request)
    if agency is None:
        return redirect('/accounts/sign-in/?next=/agency/alerts/')
    items = agency.notifications.order_by('-created_at')
    return render(request, 'agency/alerts.html', {'agency': agency, 'items': items, 'active_nav': 'alerts'})


def scorecard(request):
    agency = _staff_agency(request)
    if agency is None:
        return redirect('/accounts/sign-in/?next=/agency/scorecard/')
    reports = Report.objects.filter(agency=agency)
    totals = reports.aggregate(open_cases=Count('pk', filter=Q(status__in=['received','needs_details','routed','accepted','in_progress','resolved','reopened'])), resolved_cases=Count('pk', filter=Q(status='closed')))
    return render(request, 'agency/scorecard.html', {'agency': agency, 'totals': totals, 'active_nav': 'scorecard'})


def account(request):
    agency = _staff_agency(request)
    if agency is None:
        return redirect('/accounts/sign-in/?next=/agency/account/')
    staff = getattr(request.user, 'agency_staff', None)
    return render(request, 'agency/account.html', {'agency': agency, 'staff': staff, 'active_nav': 'account'})


def claim(request):
    """Collect a neutral agency claim request."""
    agencies = Agency.objects.exclude(status='suspended').order_by('name')
    sent = request.method == 'POST'
    return render(request, 'agency/claim.html', {'agencies': agencies, 'sent': sent})
