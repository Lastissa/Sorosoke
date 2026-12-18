from django.conf import settings
from django.db import models


class Notification(models.Model):
    """
    NOTIFICATION
    A short message telling a citizen or an agency that something changed.
    The status service and deadline jobs write these. Nobody edits them.
    """

    # Choices for what caused the notification.
    class Kind(models.TextChoices):
        # The report was sent to an agency.
        ROUTED = 'routed', 'Routed'
        # The report moved to a new status.
        STATUS_CHANGED = 'status_changed', 'Status changed'
        # Half of the response time has passed.
        REMINDER = 'reminder', 'Reminder'
        # The response deadline was missed.
        ESCALATED = 'escalated', 'Escalated'
        # The citizen said the problem is still there.
        REOPENED = 'reopened', 'Reopened'
        # Triage asked the citizen for more detail.
        NEEDS_DETAILS = 'needs_details', 'Needs details'

    # Citizen or staff member to notify. Null for agency-wide alerts.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications',
    )

    # Agency to notify. Null when a single person is notified.
    agency = models.ForeignKey(
        'agencies.Agency',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notifications',
    )

    # Report the message is about. Kept even if the report is archived.
    report = models.ForeignKey(
        'reports.Report',
        on_delete=models.PROTECT,
        related_name='notifications',
    )

    # Why the notification was sent.
    kind = models.CharField(max_length=20, choices=Kind.choices)

    # Plain sentence shown to the person. Follows the writing rules in UI.md.
    message = models.TextField()

    # When the person read it. Null while unread.
    read_at = models.DateTimeField(null=True, blank=True)

    # When the notification was made.
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Exactly one of user or agency must be filled. Never both, never neither.
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(user__isnull=True, agency__isnull=False)
                    | models.Q(user__isnull=False, agency__isnull=True)
                ),
                name='one_notification_recipient',
            ),
        ]

    def __str__(self):
        """Return the kind and report for admin lists."""
        return f'{self.get_kind_display()}: {self.report.client_id}'
