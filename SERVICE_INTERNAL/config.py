"""
PROJECT CUSTOM CONFIGURATION FILE
Holds the public contact details and site wide values, and hands them to every
template through one context processor (custom_context_processors).
"""
from django.conf import settings
from django.db import DatabaseError

from reports.models import Category
from SERVICE_INTERNAL.abstract import cache_or_run, warning_logger

# Cache key and lifetime for the category list shown in navigation.
CATEGORY_CACHE_KEY = "nav_categories"
CATEGORY_CACHE_SECONDS = 300


class About:
    """Plain values about the project. Edit them here, templates read them through the context."""

    project_name = "Sorosoke"
    project_cachphrase = "Hold everyone accountable for their actions and deed."
    version = "1.0.0"

    # CANONICAL DOMAIN FOR SEO / SOCIAL PREVIEWS / STRUCTURED DATA / EMAIL LINKS.
    # Pulled from the first entry in ALLOWED_HOSTS instead of the literal request
    # host, so a canonical tag, share preview, sitemap entry or JSON-LD url always
    # points at the real domain and never at whatever host, IP or tunnel served the request.
    domain = (
        f"{'http' if settings.DEBUG else 'https'}://{settings.ALLOWED_HOSTS[0]}"
        if settings.ALLOWED_HOSTS else ""
    )

    # SOCIALS: public pages, groups and handles. An empty string means not set yet.
    facebook = ""
    instagram = ""
    linkedin = ""
    whatsapp = ""
    tweeter = ""
    twitter_username = ""

    # CONTACTS: who people write to. Empty means not set yet.
    contact_email = ""
    partnership_email = ""
    tech_expert_email = ""
    email_support = "@lastissa11@gmail.com"
    whatsapp_dm = "https://wa.me/2349031394284"
    mobile = "+2348113577875"
    customer_support_mobile = ""

    # The interface has one fixed light theme. UI.MD forbids a theme switcher.
    theme = "light"


def build_social_links():
    """Return the social accounts that are filled in, as a list of name and url pairs."""
    links = {
        "Facebook": About.facebook,
        "Instagram": About.instagram,
        "LinkedIn": About.linkedin,
        "WhatsApp": About.whatsapp,
        "X": About.tweeter,
    }
    # Skip empty entries so templates never print a dead link.
    return [{"name": name, "url": url} for name, url in links.items() if url]


def get_category_choices():
    """Return the categories as name, slug and icon, cached so pages do not query every time.

    Returns an empty list when the table is not ready, for example before the
    first migration, so a page can still render.
    """
    def load():
        categories = Category.objects.filter(children__isnull=True).order_by("name")
        return [
            {"name": category.full_name, "slug": category.slug, "icon": category.icon}
            for category in categories
        ]

    try:
        return cache_or_run(CATEGORY_CACHE_KEY, load, CATEGORY_CACHE_SECONDS)
    except DatabaseError as error:
        warning_logger(msg=f"CONFIG: could not load categories, using an empty list ({error})")
        return []


def is_canonical_request(request):
    """Return True when the request was served on the canonical host (the first ALLOWED_HOSTS entry)."""
    if not settings.ALLOWED_HOSTS:
        return False
    # get_host may include a port, which is not part of the canonical name.
    return request.get_host().split(":")[0] == settings.ALLOWED_HOSTS[0]


def custom_context_processors(request):
    """Make the project values available to every template."""
    context = {
        "project_name": About.project_name,
        "version": About.version,
        "project_cachphrase": About.project_cachphrase,
        "site_domain": About.domain,
        "facebook": About.facebook,
        "instagram": About.instagram,
        "linkedin": About.linkedin,
        "whatsapp": About.whatsapp,
        "tweeter": About.tweeter,
        "twitter_username": About.twitter_username,
        "social_links": build_social_links(),
        "contact_email": About.contact_email,
        "nav_categories": get_category_choices(),
        "partnership_email": About.partnership_email,
        "tech_expert_email": About.tech_expert_email,
        "support_email": About.email_support,
        "whatsapp_dm": About.whatsapp_dm,
        "mobile": About.mobile,
        "customer_support_mobile": About.customer_support_mobile,
        "theme_preference": About.theme,
        # Lets templates hide production-only tags on localhost and dev machines.
        "debug": settings.DEBUG,
        # Only the exact canonical host may advertise or serve the web manifest.
        "manifest_url": "/site.webmanifest" if is_canonical_request(request) else "",
    }
    return context
