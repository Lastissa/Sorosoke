"""
REPORTS URLS
Routes for the citizen and public pages. Included from sorosoke/urls.py.
"""
from django.urls import path

from reports import views

urlpatterns = [
    path('sw.js', views.service_worker, name='service_worker'),
    # Landing page.
    path('', views.landing, name='landing'),
    # Citizen reporting flow.
    path('report/', views.ReportCreateView.as_view(), name='report_create'),
    path('my-reports/', views.my_reports, name='my_reports'),
    path('report/<uuid:client_id>/', views.report_detail, name='report_detail'),
    # Public and secure agency routes.
    path('public/', views.public_dashboard, name='public_dashboard'),
    path('secure/<str:token>/', views.secure_case, name='secure_case'),
]
