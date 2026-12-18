from django.conf import settings

# Head tag values (title, description, canonical, social cards) read by templates/base.html.


def site_context(request):
    """Make site-wide SEO values available to every template."""
    return {
        'SITE_NAME': settings.SITE_NAME,
        'SITE_URL': settings.SITE_URL,
        'SITE_DESCRIPTION': settings.SITE_DESCRIPTION,
        'SITE_KEYWORDS': settings.SITE_KEYWORDS,
        'CONTACT_EMAIL': settings.CONTACT_EMAIL,
    }
