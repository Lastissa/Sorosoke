"""Agency portal and claim routes."""

from django.urls import path

from agencies import views

urlpatterns = [
    path('available/', views.available_agencies, name='available_agencies'),
    path('cases/', views.case_queue, name='agency_cases'),
    path('cases/<uuid:client_id>/', views.case_detail, name='agency_case_detail'),
    path('alerts/', views.alerts, name='agency_alerts'),
    path('scorecard/', views.scorecard, name='agency_scorecard'),
    path('account/', views.account, name='agency_account'),
    path('claim/', views.claim, name='agency_claim'),
]
