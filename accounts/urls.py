from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from django.views.generic import TemplateView

from . import public_views, views
from . import workspace
from .roles import Role


app_name = 'accounts'

urlpatterns = [
    path('cabinet/profile/', workspace.profile, name='profile'),
    path('cabinet/password/', workspace.ChangePassword.as_view(), name='password'),
    path('control/<slug:area>/', workspace.control, name='control'),
    path('control/<slug:area>/new/', workspace.edit, name='new'),
    path('control/<slug:area>/<int:pk>/', workspace.edit, name='edit'),
    path('', TemplateView.as_view(template_name='accounts/home.html'), name='home'),
    path('conferences/', public_views.conferences, name='conferences'),
    path('sections/', public_views.sections, name='sections'),
    path('dates/', public_views.dates, name='dates'),
    path('program/', public_views.program, name='program'),
    path('contacts/', public_views.contacts, name='contacts'),
    path(
        'participation/',
        TemplateView.as_view(template_name='accounts/participation.html', extra_context={'page_title': 'Участие'}),
        name='participation',
    ),
    path(
        'paper-guide/',
        TemplateView.as_view(template_name='accounts/paper_guide.html', extra_context={'page_title': 'Требования к докладу'}),
        name='paper-guide',
    ),
    path(
        'materials/',
        TemplateView.as_view(template_name='accounts/materials.html', extra_context={'page_title': 'Памятка участника'}),
        name='materials',
    ),
    path(
        'faq/',
        TemplateView.as_view(template_name='accounts/faq.html', extra_context={'page_title': 'Частые вопросы'}),
        name='faq',
    ),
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
