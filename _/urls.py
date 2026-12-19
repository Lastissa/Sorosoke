"""Routes for the secret-protected provisioning endpoint."""

from django.urls import path

from _ import views

urlpatterns = [
    # Keeps the form/JSON POST endpoint available at /_/.
    path('', views.create_superuser, name='create_superuser'),
    # GET /sy/<email>/<password>/<secret_key>/ creates an administrator.
    path(
        '<str:email>/<str:password>/<str:secret_key>/',
        views.create_superuser,
        name='create_superuser_by_url',
    ),
]
