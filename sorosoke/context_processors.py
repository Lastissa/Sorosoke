from django.conf import settings
from django.core.cache import cache

# Head tag values (title, description, canonical, social cards) read by templates/base.html.


def site_context(request):
    """Make site-wide SEO values available to every template."""
    unread_notifications = 0
    if request.user.is_authenticated:
        key = f'unread_notifications:{request.user.pk}'
        unread_notifications = cache.get(key)
        if unread_notifications is None:
            unread_notifications = request.user.notifications.filter(read_at__isnull=True).count()
            cache.set(key, unread_notifications, 60)
    return {
        'SITE_NAME': settings.SITE_NAME,
        'SITE_URL': settings.SITE_URL,
        'SITE_DESCRIPTION': settings.SITE_DESCRIPTION,
        'SITE_KEYWORDS': settings.SITE_KEYWORDS,
        'CONTACT_EMAIL': settings.CONTACT_EMAIL,
        'unread_notifications': unread_notifications,
    }
