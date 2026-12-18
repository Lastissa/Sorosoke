import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class Category(models.Model):
    """
    CATEGORY
    A short list of problem types a citizen can choose from.
    The administrator keeps this list. Triage may correct the citizen's choice.
    """

    # Name shown on the report form and in lists. Must be unique.
    name = models.CharField(max_length=100, unique=True)

    # Short unique name used in links and filters.
    slug = models.SlugField(max_length=100, unique=True)

    # Name of the symbol in the shared icon sprite.
    icon = models.CharField(max_length=50)

    # When this category was added.
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # The word category is plural in admin lists.
        verbose_name_plural = 'categories'

    def __str__(self):
        """Return the category name for selects and lists."""
        return self.name


class CategoryAgencyMapping(models.Model):
    """
    CATEGORY AGENCY MAPPING
    The fallback routing table that sends a category and area to one agency.
    It must keep working when the AI service is unavailable.
    """

    # Problem type this rule routes.
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='agency_mappings',
    )

    # Agency that receives reports matched by this rule.
    agency = models.ForeignKey(
        'agencies.Agency',
        on_delete=models.PROTECT,
        related_name='category_mappings',
    )

    # Area this rule applies to. Null means the default for the whole state.
    area = models.ForeignKey(
        'agencies.LocalGovernmentArea',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='category_mappings',
    )

    # When this rule was made.
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # One agency per category and area, so routing never has two answers.
        constraints = [
            models.UniqueConstraint(
                fields=['category', 'area'],
                name='one_agency_per_category_area',
            ),
        ]

    def __str__(self):
        """Return the rule in plain words for admin lists."""
        area = self.area.name if self.area else 'Kwara State'
        return f'{self.category.name} in {area} goes to {self.agency.name}'


class Report(models.Model):
    """
    REPORT
    A problem sent by a citizen and tracked until it is fixed.
    Citizens create reports. Only the routing service and the status service change them.
    """

    # Choices for where a report stands in the tracking timeline.
    class Status(models.TextChoices):
        # Saved on the server, triage is not finished.
        RECEIVED = 'received', 'Received'
        # Triage asked the citizen for more detail.
        NEEDS_DETAILS = 'needs_details', 'Received'
        # Sent to an agency.
        ROUTED = 'routed', 'Sent to agency'
        # The agency accepted the case.
        ACCEPTED = 'accepted', 'Accepted'
        # The agency is working on it.
        IN_PROGRESS = 'in_progress', 'In progress'
        # The agency says it is fixed and uploaded evidence.
        RESOLVED = 'resolved', 'Fixed'
        # The citizen says the problem is still there.
        REOPENED = 'reopened', 'Still there'
        # The agency declined the case.
        REJECTED = 'rejected', 'Not accepted'
        # The citizen confirmed the fix.
        CLOSED = 'closed', 'Fixed'

    # Choices for how serious the problem is. Null means triage has not set it.
    class Severity(models.TextChoices):
        # Small problem, no immediate danger.
        LOW = 'low', 'Low'
        # Needs attention but can wait.
        MEDIUM = 'medium', 'Medium'
        # Needs attention soon.
        URGENT = 'urgent', 'Urgent'
        # Danger to people. Must be handled first.
        HAZARD = 'hazard', 'Hazard'

    # Made on the phone. Sending it twice never creates a second report.
    client_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    # Account that sent the report. Kept for the audit trail.
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='reports',
    )

    # Citizen's choice. Null until set, and triage may correct it.
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reports',
    )

    # What the citizen wrote, in any language. Blank when a photo says it all.
    description = models.TextField(blank=True)

    # Nearby street or landmark in plain words.
    landmark = models.CharField(max_length=255, blank=True)

    # Position captured on the phone. Both are null when location was denied.
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )

    # Local government area of the problem. Null until the citizen picks one.
    area = models.ForeignKey(
        'agencies.LocalGovernmentArea',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reports',
    )

    # Agency that received the case. Null until routing runs.
    agency = models.ForeignKey(
        'agencies.Agency',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reports',
    )

    # Current place in the timeline. Only change_status may set this.
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.RECEIVED,
    )

    # Seriousness chosen by triage. Null until triage finishes.
    severity = models.CharField(
        max_length=20,
        choices=Severity.choices,
        null=True,
        blank=True,
    )

    # Points to the main report when this one is a duplicate. Null for the main report.
    merged_into = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='duplicates',
    )

    # When the citizen made the report on the phone. May be earlier than created_at.
    captured_at = models.DateTimeField(default=timezone.now)

    # Deadline for the agency's first response. Null until the case is routed.
    response_due_at = models.DateTimeField(null=True, blank=True)

    # When the halfway reminder was sent. Null if none was sent.
    reminder_sent_at = models.DateTimeField(null=True, blank=True)

    # When the case was escalated. Null if it was not escalated.
    escalated_at = models.DateTimeField(null=True, blank=True)

    # When the citizen confirmed the fix. Null while the case is open.
    closed_at = models.DateTimeField(null=True, blank=True)

    # When the report reached the server.
    created_at = models.DateTimeField(auto_now_add=True)

    # Last change to the report.
    updated_at = models.DateTimeField(auto_now=True)

    def reported_by_count(self):
        """Return how many people reported this problem, counting merged duplicates."""
        return 1 + self.duplicates.count()

    def __str__(self):
        """Return the client id and category for admin lists."""
        return f'{self.client_id} ({self.category.name if self.category else "uncategorised"})'


class ReportMedia(models.Model):
    """
    REPORT MEDIA
    A photo attached to a report or added as proof of a fix.
    Citizens and agencies upload these. The browser compresses them first.
    """

    # Choices for why the photo was added.
    class Kind(models.TextChoices):
        # Photo from the citizen with the first report.
        REPORT = 'report', 'Report'
        # Photo from the agency showing the fix.
        EVIDENCE = 'evidence', 'Evidence'
        # Photo from the citizen saying the problem is still there.
        RECHECK = 'recheck', 'Recheck'

    # Report the photo belongs to. Photos are never deleted with a report.
    report = models.ForeignKey(
        Report,
        on_delete=models.PROTECT,
        related_name='media',
    )

    # The image file, already compressed in the browser.
    image = models.ImageField(upload_to='reports/')

    # Why this photo was added. Starts as Report.
    kind = models.CharField(max_length=10, choices=Kind.choices, default=Kind.REPORT)

    # Person who uploaded it. Null for uploads through a secure link.
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='uploaded_media',
    )

    # When the photo was uploaded.
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the report and photo kind for admin lists."""
        return f'{self.report.client_id}: {self.get_kind_display()}'


class StatusUpdate(models.Model):
    """
    STATUS UPDATE
    One row for every change to a report. This is the timeline and audit record.
    The system writes these rows. Nobody edits or deletes them.
    """

    # Report that changed.
    report = models.ForeignKey(
        Report,
        on_delete=models.PROTECT,
        related_name='updates',
    )

    # The new status. Only change_status sets it.
    status = models.CharField(max_length=20, choices=Report.Status.choices)

    # Plain note from the actor. Blank when there is nothing to add.
    note = models.TextField(blank=True)

    # Person who made the change. Null for system and secure link actions.
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='status_updates',
    )

    # Secure link used, when the agency had no account. Null otherwise.
    via_secure_link = models.ForeignKey(
        'SecureCaseLink',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='status_updates',
    )

    # When the change happened.
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the report and new status for the timeline."""
        return f'{self.report.client_id}: {self.get_status_display()}'


class TriageResult(models.Model):
    """
    TRIAGE RESULT
    The category, severity, agency and written summary chosen for one report.
    The triage service writes this once. The administrator may read it, not edit it.
    """

    # Choices for what produced the result.
    class Source(models.TextChoices):
        # The AI service produced the result.
        AI = 'ai', 'AI'
        # The fallback table produced the result because AI failed or was unsure.
        FALLBACK = 'fallback', 'Fallback'

    # Report this result belongs to. One result per report.
    report = models.OneToOneField(
        Report,
        on_delete=models.PROTECT,
        related_name='triage',
    )

    # Category chosen by triage. Null when it could not decide.
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='triage_results',
    )

    # Seriousness chosen by triage. Null when it could not decide.
    severity = models.CharField(
        max_length=20,
        choices=Report.Severity.choices,
        null=True,
        blank=True,
    )

    # Agency chosen by triage. Null when it could not decide.
    agency = models.ForeignKey(
        'agencies.Agency',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='triage_results',
    )

    # How sure the AI was, from 0 to 1. Null for the fallback table.
    confidence = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        null=True,
        blank=True,
    )

    # Formal complaint text in English sent to the agency.
    summary = models.TextField()

    # Where the result came from. Starts as AI.
    source = models.CharField(
        max_length=10,
        choices=Source.choices,
        default=Source.AI,
    )

    # Why the fallback table was used. Blank for AI results.
    failure_note = models.TextField(blank=True)

    # When triage ran.
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the report and source for admin lists."""
        return f'{self.report.client_id}: {self.get_source_display()}'


class SecureCaseLink(models.Model):
    """
    SECURE CASE LINK
    A one-case link emailed to an agency that has not claimed an account.
    The administrator never sees the raw token. Every use is logged.
    """

    # The single report this link can open.
    report = models.ForeignKey(
        Report,
        on_delete=models.PROTECT,
        related_name='secure_links',
    )

    # Agency the link was sent to.
    agency = models.ForeignKey(
        'agencies.Agency',
        on_delete=models.PROTECT,
        related_name='secure_links',
    )

    # Hash of the token. The raw token exists only inside the email.
    token_hash = models.CharField(max_length=255, unique=True)

    # When the link stops working. Set to 7 days after creation.
    expires_at = models.DateTimeField()

    # How many times the link was used. Starts at 0.
    use_count = models.PositiveIntegerField(default=0)

    # Last time the link was used. Null until the first use.
    last_used_at = models.DateTimeField(null=True, blank=True)

    # When the link was made.
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the report and use count for admin lists."""
        return f'{self.report.client_id}: used {self.use_count} times'
