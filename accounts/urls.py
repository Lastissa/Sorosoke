"""Account routes for the citizen sign-in and sign-up flow."""

from django.urls import path

from accounts import views

urlpatterns = [
    path('sign-in/', views.sign_in, name='sign_in'),
    path('sign-up/', views.sign_up, name='sign_up'),
    path('resend-activation/', views.resend_activation, name='resend_activation'),
    path('sign-out/', views.sign_out, name='sign_out'),
    path('profile/', views.profile, name='profile'),
    path('activate/<str:token>/', views.activate_account, name='activate_account'),
    path('password-reset/', views.password_reset_request, name='password_reset_request'),
    path('password-reset/<str:token>/', views.password_reset_confirm, name='password_reset_confirm'),
]
