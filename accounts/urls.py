from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from django.views.generic import TemplateView

from . import views
from .roles import Role


app_name = 'accounts'

urlpatterns = [
    path('', TemplateView.as_view(template_name='accounts/home.html'), name='home'),
    path('register/', views.register, name='register'),
    path(
        'login/',
        LoginView.as_view(
            template_name='accounts/login.html',
            redirect_authenticated_user=True,
        ),
        name='login',
    ),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('cabinet/', views.dashboard, name='dashboard'),
    path(
        'cabinet/participant/',
        views.role_dashboard,
        {'role': Role.PARTICIPANT},
        name='participant',
    ),
    path(
        'cabinet/organizer/',
        views.role_dashboard,
        {'role': Role.ORGANIZER},
        name='organizer',
    ),
    path(
        'cabinet/administrator/',
        views.role_dashboard,
        {'role': Role.ADMINISTRATOR},
        name='administrator',
    ),
]
