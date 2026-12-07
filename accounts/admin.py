from django.contrib import admin

from .models import Feedback


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ['subject', 'name', 'email', 'created_at', 'is_read']
    list_filter = ['is_read']
    search_fields = ['subject', 'name', 'email']
    readonly_fields = ['name', 'email', 'subject', 'text', 'created_at']

    def has_add_permission(self, request):
        return False
