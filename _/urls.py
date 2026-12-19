"""Routes for the secret-protected provisioning endpoint."""

from django.urls import path

from _ import views

urlpatterns = [
    path('sy/admin/<email:str>/<password:str>/<secret:str>/', )
]
