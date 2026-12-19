from django.contrib import admin

from accounts.models import AgencyClaimRequest


@admin.register(AgencyClaimRequest)
class AgencyClaimRequestAdmin(admin.ModelAdmin):
    list_display = ('agency', 'entered_email', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('agency__name', 'entered_email', 'description', 'note')
    readonly_fields = (
        'agency',
        'entered_email',
        'description',
        'note',
        'token_hash',
        'expires_at',
        'used_at',
        'status',
        'reviewed_by',
        'review_note',
        'created_at',
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
