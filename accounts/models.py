from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models


class UserManager(BaseUserManager):
    """Build accounts that sign in with an email address instead of a username."""

    def create_user(self, email, full_name, password=None, **extra_fields):
        """Create one ordinary account and store the password as a hash."""
        if not email:
            raise ValueError('An email address is required.')
        if not full_name:
            raise ValueError('A full name is required.')

        email = self.normalize_email(email).lower()
        user = self.model(email=email, full_name=full_name, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, full_name, password=None, **extra_fields):
        """Create the platform administrator with admin and superuser rights."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('A superuser must have is_staff set to True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('A superuser must have is_superuser set to True.')

        return self.create_user(email, full_name, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    USER
    A person who uses SOROSOKE: a citizen or a member of agency staff.
    Citizens create their own accounts. Only the administrator gets is_staff.
    """

    # Login name. Stored in lowercase so the same address cannot be used twice.
    email = models.EmailField(unique=True)

    # Name shown to an agency on a case. Never shown on public pages.
    full_name = models.TextField()

    # Optional profile photo. Citizens may remove it and the account falls back to initials.
    profile_image = models.ImageField(upload_to='profiles/', null=True, blank=True)

    # False until the person opens the signed confirmation link. Reports are not routed while false.
    email_verified = models.BooleanField(default=False)

    # False blocks sign-in without deleting the account.
    is_active = models.BooleanField(default=True)

    # Allows entry to Django admin. Only the platform administrator has this.
    is_staff = models.BooleanField(default=False)

    # When the account was made.
    created_at = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    def __str__(self):
        """Return the email address as the readable name of the account."""
        return self.email


class AgencyStaff(models.Model):
    """
    AGENCY STAFF
    Links one person to one agency and says whether they are the head.
    The head invites staff. Only the administrator changes who the head is.
    """

    # Choices for the person's place in the agency.
    class Role(models.TextChoices):
        # One person runs the agency account.
        HEAD = 'head', 'Head'
        # A person invited by the head. Cannot invite others.
        STAFF = 'staff', 'Staff'

    # The person. One account can belong to at most one agency.
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='agency_staff',
    )

    # The agency they work for. Kept even if the account is no longer active.
    agency = models.ForeignKey(
        'agencies.Agency',
        on_delete=models.PROTECT,
        related_name='staff',
    )

    # Head or staff. Starts as staff when the head invites someone.
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STAFF)

    # When this link was made.
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # An agency can never have two head accounts.
        constraints = [
            models.UniqueConstraint(
                fields=['agency'],
                condition=models.Q(role='head'),
                name='one_head_per_agency',
            ),
        ]

    def __str__(self):
        """Return the person's email and role for admin lists."""
        return f'{self.user.email} ({self.get_role_display()})'


class AgencyClaimRequest(models.Model):
    """
    AGENCY CLAIM REQUEST
    Records a request from someone claiming an agency.
    The administrator reviews it. The raw link token is never stored here.
    """

    # Choices for the claim's progress.
    class Status(models.TextChoices):
        # Claim form was submitted and is waiting for administrator review.
        RECEIVED = 'received', 'Received'
        # Claim link was sent to the official email.
        SENT = 'sent', 'Sent'
        # Person opened the link. Waiting for the administrator.
        AWAITING_REVIEW = 'awaiting_review', 'Awaiting review'
        # Administrator approved the claim and created the head account.
        APPROVED = 'approved', 'Approved'
        # Administrator refused the claim.
        REJECTED = 'rejected', 'Rejected'

    # The agency the person says they work for.
    agency = models.ForeignKey(
        'agencies.Agency',
        on_delete=models.PROTECT,
        related_name='claim_requests',
    )

    # The official contact address supplied by the claimant.
    entered_email = models.EmailField()

    # Claimant's required explanation of the agency's work and responsibilities.
    description = models.TextField(default='')

    # Optional additional context supplied by the claimant.
    note = models.TextField(blank=True, default='')

    # Hash of the one-time token. Empty until an administrator sends a claim link.
    token_hash = models.TextField(blank=True, default='')

    # When the claim link stops working. Set when the link is sent.
    expires_at = models.DateTimeField(null=True, blank=True)

    # When the link was opened. Null means it was never used.
    used_at = models.DateTimeField(null=True, blank=True)

    # Current stage of the claim. Starts as Received.
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.RECEIVED,
    )

    # The administrator who approved or rejected. Null while waiting.
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_claims',
    )

    # Why the administrator approved or rejected the claim.
    review_note = models.TextField(blank=True)

    # When the request was made.
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the agency and claim stage for admin lists."""
        return f'{self.agency.name}: {self.get_status_display()}'


class ActionLog(models.Model):
    """
    ACTION LOG
    A permanent record of administrator actions and secure link use.
    Only the system writes these rows. Nobody edits or deletes them.
    """

    # Person who did the action. Null for system actions.
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='actions',
    )

    # Short code for the action, for example agency_approved.
    action = models.TextField()

    # Report involved, if any. Null for agency-only actions.
    report = models.ForeignKey(
        'reports.Report',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='action_logs',
    )

    # Agency involved, if any. Null for citizen-only actions.
    agency = models.ForeignKey(
        'agencies.Agency',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='action_logs',
    )

    # Extra detail such as the old and new head account.
    detail = models.TextField(blank=True)

    # When the action happened.
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the action code and time for admin lists."""
        return f'{self.action} at {self.created_at:%Y-%m-%d %H:%M}'
