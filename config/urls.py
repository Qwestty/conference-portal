from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('submissions/', include('submissions.urls')),
    path('', include('accounts.urls')),
]
