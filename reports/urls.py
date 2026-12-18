"""
REPORTS URLS
Routes for the citizen and public pages. Included from sorosoke/urls.py.
"""
from django.urls import path

from reports import views

urlpatterns = [
    # Landing page.
    path('', views.landing, name='landing'),
]
