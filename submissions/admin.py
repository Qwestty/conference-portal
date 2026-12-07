from django.contrib import admin

from accounts.roles import ORGANIZERS_GROUP

from .models import Conference, Section


class SectionInline(admin.TabularInline):
    model = Section
    extra = 1


@admin.register(Conference)
class ConferenceAdmin(admin.ModelAdmin):
    list_display = ['title', 'submission_deadline', 'event_date']
    prepopulated_fields = {'slug': ['title']}
    filter_horizontal = ['organizers']
    inlines = [SectionInline]

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if db_field.name == 'organizers':
            kwargs['queryset'] = db_field.remote_field.model.objects.filter(
                groups__name=ORGANIZERS_GROUP,
                is_active=True,
                is_superuser=False,
            ).order_by('username')
        return super().formfield_for_manytomany(db_field, request, **kwargs)
