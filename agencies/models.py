from django.db import models


class LocalGovernmentArea(models.Model):
    """
    LOCAL GOVERNMENT AREA
    One of the 16 local government areas of Kwara State.
    The administrator keeps this list. Reports and routing rules point to it.
    """

    # Official name of the area, for example Ilorin West. Unique avoids duplicates.
    name = models.CharField(max_length=100, unique=True)

    # When this area was added to the list.
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        """Return the area name for selects and admin lists."""
        return self.name


class Agency(models.Model):
    """
    AGENCY
    A government office that receives reports from SOROSOKE.
    Only the administrator creates these records. The agency claims the account later.
    """

    # Choices for the verification stage of an agency.
    class Status(models.TextChoices):
        # Created by the administrator, nobody has claimed it yet.
        LISTED = 'listed', 'Listed'
        # Claimed by someone, waiting for the administrator to approve.
        PENDING_CHECK = 'pending_check', 'Pending check'
        # Approved. Full portal access and the verified badge.
        VERIFIED = 'verified', 'Verified'
        # Access removed by the administrator.
        SUSPENDED = 'suspended', 'Suspended'

    # Official name shown to citizens. Must be unique so there are no duplicate agencies.
    name = models.CharField(max_length=200, unique=True)

    # Short unique name used in links.
    slug = models.SlugField(max_length=200, unique=True)

    # The only address that receives claim links and secure case links.
    # Null means the administrator has not confirmed one yet. No email is sent to
    # this agency until it is filled in, and the administrator is told instead.
    official_email = models.EmailField(null=True, blank=True)

    # Phone shown as a tel link. Blank means no phone is published.
    phone = models.CharField(max_length=30, blank=True)

    # Current verification stage. Starts as Listed.
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.LISTED,
    )

    # Areas the agency covers. Empty means the whole state.
    areas = models.ManyToManyField(
        LocalGovernmentArea,
        blank=True,
        related_name='agencies',
    )

    # Office above this one, shown when a case is escalated.
    supervising_office_name = models.CharField(max_length=200, blank=True)

    # Where escalations go. Blank means escalations go to the administrator.
    supervising_office_email = models.EmailField(blank=True)

    # When the agency record was created.
    created_at = models.DateTimeField(auto_now_add=True)

    # Last change to the agency record, made by the administrator.
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        """Return the official name for selects, lists and links."""
        return self.name
