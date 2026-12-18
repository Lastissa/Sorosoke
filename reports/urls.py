"""
REPORTS URLS
Routes for the citizen and public pages. Included from sorosoke/urls.py.
"""
from django.urls import path

from reports import views

urlpatterns = [
    # Landing page.
    path('', views.landing, name='landing'),
    # Citizen reporting flow.
    path('report/', views.report_create, name='report_create'),
    path('my-reports/', views.my_reports, name='my_reports'),
    path('report/<uuid:client_id>/', views.report_detail, name='report_detail'),
]
