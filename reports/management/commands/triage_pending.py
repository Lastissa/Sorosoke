"""Run triage for received reports that have no triage result."""

from django.core.management.base import BaseCommand

from reports.models import Report
from reports.triage import triage_report


class Command(BaseCommand):
    """Find pending reports and run triage for each one."""

    help = 'Run triage for received reports without a TriageResult.'

    def handle(self, *args, **options):
        pending = Report.objects.filter(status=Report.Status.RECEIVED, triage__isnull=True)
        count = pending.count()
        for report in pending.iterator():
            triage_report(report.pk)
        self.stdout.write(self.style.SUCCESS(f'Triage started for {count} report(s).'))
