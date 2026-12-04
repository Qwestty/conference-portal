from django.urls import path

from . import views


app_name = 'submissions'

urlpatterns = [
    path('', views.submission_list, name='list'),
    path('new/', views.create_submission, name='create'),
    path('<int:pk>/', views.submission_detail, name='detail'),
    path('<int:pk>/review/', views.review_submission, name='review'),
    path('<int:pk>/revise/', views.revise_submission, name='revise'),
    path('<int:pk>/file/', views.download_attachment, name='download'),
    path('<int:pk>/file/<int:version>/', views.download_attachment, name='download-version'),
]
