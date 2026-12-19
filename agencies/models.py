from django.core.exceptions import ValidationError
from django.db import models


class State(models.Model):
    """A Nigerian state or the Federal Capital Territory."""

    name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return self.name


class LocalGovernmentArea(models.Model):
    """
    LOCAL GOVERNMENT AREA
    An LGA belonging to one state or territory.
    The administrator keeps this list. Reports and routing rules point to it.
    """

    name = models.CharField(max_length=100)

    state = models.ForeignKey(
        State,
        on_delete=models.PROTECT,
        related_name='local_government_areas',
    )

    # When this area was added to the list.
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['state', 'name'],
                name='unique_lga_name_per_state',
            ),
        ]

    def __str__(self):
        """Return the LGA and its state for selects and admin lists."""
        return f'{self.name}, {self.state.name}' if self.state_id else self.name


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

    # Public description used to explain the agency's responsibilities.
    description = models.TextField(blank=True)

    # Short unique name used in links.
    slug = models.SlugField(max_length=200, unique=True)

    # Parent organization or office, when this agency is part of a real hierarchy.
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='children',
    )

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

    def clean(self):
        """Prevent an agency from becoming its own parent or descendant."""
        super().clean()
        if self.parent_id and (
            self.parent_id == self.pk
            or any(ancestor.pk == self.pk for ancestor in self.parent.get_ancestors())
        ):
            raise ValidationError({'parent': 'An agency cannot be its own parent or descendant.'})

    def get_ancestors(self):
        """Return this agency followed by its parents, nearest first."""
        ancestors = []
        seen = set()
        agency = self
        while agency is not None:
            identity = agency.pk if agency.pk is not None else id(agency)
            if identity in seen:
                break
            seen.add(identity)
            ancestors.append(agency)
            agency = agency.parent
        return ancestors
