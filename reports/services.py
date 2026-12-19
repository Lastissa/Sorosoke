from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from accounts.models import ActionLog
from notifications.models import Notification
from reports.models import Report, StatusUpdate
from SERVICE_INTERNAL.email import send_status_email

# The only status changes the system allows. Anything else is refused.
ALLOWED_CHANGES = {
    Report.Status.RECEIVED: {
        Report.Status.ROUTED,
        Report.Status.NEEDS_DETAILS,
    },
    Report.Status.NEEDS_DETAILS: {Report.Status.RECEIVED},
    Report.Status.ROUTED: {Report.Status.ACCEPTED, Report.Status.REJECTED},
    Report.Status.REJECTED: {Report.Status.ROUTED},
    Report.Status.ACCEPTED: {
        Report.Status.IN_PROGRESS,
        Report.Status.REJECTED,
    },
    Report.Status.IN_PROGRESS: {Report.Status.RESOLVED},
    Report.Status.RESOLVED: {Report.Status.CLOSED, Report.Status.REOPENED},
    Report.Status.REOPENED: {Report.Status.IN_PROGRESS},
}

# Changes made by the system, with no person acting.
SYSTEM_CHANGES = {
    (Report.Status.RECEIVED, Report.Status.ROUTED),
    (Report.Status.RECEIVED, Report.Status.NEEDS_DETAILS),
    (Report.Status.REJECTED, Report.Status.ROUTED),
}


def get_response_deadline(start=None):
    """Return the time an agency must respond by, counted from start (default: now).

    Demo mode uses the short demo deadline. Production uses the fixed hours from settings.
    """
    start = start or timezone.now()
    if settings.DEMO_MODE:
        return start + timedelta(minutes=settings.DEMO_RESPONSE_DEADLINE_MINUTES)
    return start + timedelta(hours=settings.DEFAULT_RESPONSE_DEADLINE_HOURS)


def _is_agency_actor(actor, report, secure_link):
    """Return True when the actor may act on this report for its agency."""
    if report.agency is None or report.agency.status == 'suspended':
        return False
    if secure_link is not None:
        return secure_link.agency_id == report.agency_id
    if actor is None:
        return False
    staff = getattr(actor, 'agency_staff', None)
    return staff is not None and staff.agency_id == report.agency_id


def change_status(report, new_status, actor, note='', secure_link=None, message=''):
    """Move a report to a new status, write the timeline row and notify people.

    message is optional. It replaces the default sentence sent to the citizen, for example
    the question triage asks or the name of the agency a report was sent to.
    """
    old_status = report.status

    if new_status not in ALLOWED_CHANGES.get(old_status, set()):
        raise ValueError(f'Cannot move a report from {old_status} to {new_status}.')

    pair = (old_status, new_status)
    if pair in SYSTEM_CHANGES:
        if actor is not None or secure_link is not None:
            raise ValueError('Only the system may make this status change.')
    elif pair in {
        (Report.Status.RESOLVED, Report.Status.CLOSED),
        (Report.Status.RESOLVED, Report.Status.REOPENED),
    }:
        if actor is None or actor.pk != report.reporter_id:
            raise ValueError('Only the citizen who sent this report may close or reopen it.')
    elif not _is_agency_actor(actor, report, secure_link):
        raise ValueError('This person may not change this case.')

    if new_status == Report.Status.RESOLVED:
        if not report.media.filter(kind='evidence').exists():
            raise ValueError('A photo of the fix is required before marking it resolved.')

    if secure_link is not None:
        if secure_link.expires_at <= timezone.now():
            raise ValueError('This secure link has expired.')
        secure_link.use_count += 1
        secure_link.last_used_at = timezone.now()
        secure_link.save(update_fields=['use_count', 'last_used_at'])
        ActionLog.objects.create(
            actor=None,
            action='secure_link_used',
            report=report,
            agency=report.agency,
            detail=f'Secure link {secure_link.pk} used for {report.client_id}.',
        )

    StatusUpdate.objects.create(
        report=report,
        status=new_status,
        note=note,
        actor=actor,
        via_secure_link=secure_link,
    )

    report.status = new_status
    if new_status == Report.Status.CLOSED:
        report.closed_at = timezone.now()
    elif new_status == Report.Status.REOPENED:
        report.closed_at = None
    # The response clock starts each time the report is sent to an agency.
    if new_status == Report.Status.ROUTED:
        report.response_due_at = get_response_deadline()
    report.save()

    label = Report.Status(new_status).label

    # This function is the only place that tells the citizen about a status change.
    # Callers such as triage pass message to replace the default sentence, so the citizen gets one notice.
    if report.reporter_id:
        reporter = report.reporter
        Notification.objects.create(
            user_id=report.reporter_id,
            report=report,
            kind=Notification.Kind.STATUS_CHANGED,
            message=message or f'Your report {report.client_id} is now {label}.',
        )
        send_status_email(reporter, report, label)

    # People whose report was merged into this one follow the main report's progress.
    # Their own report stays as it is, so each notice points to their own report.
    for duplicate in report.duplicates.exclude(reporter_id=report.reporter_id):
        Notification.objects.create(
            user_id=duplicate.reporter_id,
            report=duplicate,
            kind=Notification.Kind.STATUS_CHANGED,
            message=f'The problem you reported is now {label}.',
        )
    if report.agency_id and actor is not None and actor.pk != report.reporter_id:
        Notification.objects.create(
            agency_id=report.agency_id,
            report=report,
            kind=Notification.Kind.STATUS_CHANGED,
            message=f'Case {report.client_id} is now {label}.',
        )

    return report
