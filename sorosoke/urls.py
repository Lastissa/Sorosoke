"""
PROJECT URLS
Top level routes. Each app owns its own urls.py and is included here.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic.base import RedirectView

handler404 = 'sorosoke.views.page_not_found'

urlpatterns = [
    path('_admin/', admin.site.urls),
    path('_/', include('_.urls')),
    path('sy/', include('_.urls')),
    # Account pages needed before a citizen can use the report flow.
    path('accounts/', include('accounts.urls')),
    path('agency/', include('agencies.urls')),
    path('favicon.ico', RedirectView.as_view(url = "https://sorosoke.onrender.com/static/img/logo.png")),
    # Landing page and citizen pages.
    path('', include('reports.urls')),
]

# Serve uploaded photos while developing. In production the web server does this.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
