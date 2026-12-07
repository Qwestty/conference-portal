from django.urls import path

from . import planning, views


app_name = 'submissions'

urlpatterns = [
    path('', views.submission_list, name='list'),
    path('new/', views.create_submission, name='create'),
    path('notifications/', views.notifications, name='notifications'),
    path('my-program/', planning.my_program, name='my-program'),
    path('program/', planning.manage_program, name='manage-program'),
    path('program/<int:pk>/', planning.edit_program, name='edit-program'),
    path('reports/', planning.reports, name='reports'),
    path('<int:pk>/', views.submission_detail, name='detail'),
    path('<int:pk>/messages/', views.conversation, name='conversation'),
    path('<int:pk>/review/', views.review_submission, name='review'),
    path('<int:pk>/revise/', views.revise_submission, name='revise'),
    path('<int:pk>/file/', views.download_attachment, name='download'),
    path('<int:pk>/file/<int:version>/', views.download_attachment, name='download-version'),
]
