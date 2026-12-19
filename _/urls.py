"""Routes for the secret-protected provisioning endpoint."""

from django.urls import path

from _ import views

urlpatterns = [
    path('', views.CreateSuperuserView.as_view(), name='create_superuser'),
    path('admin/', views.CreateSuperuserView.as_view(), name='create_superuser_admin'),
]
