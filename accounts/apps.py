from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Configure the accounts app and set the admin site name."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'

    def ready(self):
        """Set the Django admin title when the app is loaded."""
        from django.contrib import admin

        admin.site.site_title = 'SOROSOKE'
        admin.site.site_header = 'SOROSOKE'
        admin.site.index_title = 'SOROSOKE'
