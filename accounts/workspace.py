from django import forms
from django.contrib import messages
from django.contrib.admin.models import ADDITION, CHANGE, LogEntry
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, User
from django.contrib.auth.views import PasswordChangeView
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from submissions.models import Conference, Section, Submission
from .models import Feedback, Profile
from .roles import ORGANIZERS_GROUP


class ProfileForm(forms.ModelForm):
    first_name = forms.CharField(label='Имя', max_length=150, required=False)
    last_name = forms.CharField(label='Фамилия', max_length=150, required=False)
    email = forms.EmailField(label='Электронная почта', required=False, max_length=254)

    class Meta:
        model = Profile
        fields = ['last_name', 'first_name', 'patronymic', 'email', 'phone',
                  'organization', 'faculty', 'study_group']


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def profile(request):
    user = request.user
    instance = Profile.objects.filter(user=user).first() or Profile(user=user)
    fields = ['first_name', 'last_name', 'email']
    form = ProfileForm(request.POST if request.method == 'POST' else None,
                       instance=instance, initial={key: getattr(user, key) for key in fields})
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            for key in fields:
                setattr(user, key, form.cleaned_data[key])
            user.save(update_fields=fields)
            Profile.objects.update_or_create(user=user, defaults={
                key: value for key, value in form.cleaned_data.items() if key not in fields
            })
        messages.success(request, 'Профиль сохранён.')
        return redirect('accounts:profile')
    return render(request, 'accounts/editor.html', {'form': form, 'title': 'Мой профиль', 'personal': True})


class ChangePassword(PasswordChangeView):
    template_name = 'accounts/editor.html'
    success_url = reverse_lazy('accounts:profile')
    extra_context = {'title': 'Изменить пароль'}

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Пароль изменён.')
        return response


class ConferenceForm(forms.ModelForm):
    class Meta:
        model = Conference
        fields = ['title', 'slug', 'description', 'submission_deadline', 'event_date', 'organizers']
        widgets = {key: forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'})
                   for key in ['submission_deadline', 'event_date']}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        organizers = User.objects.filter(groups__name=ORGANIZERS_GROUP, is_superuser=False)
        self.fields['organizers'].queryset = organizers.order_by('username')

    def clean(self):
        data = super().clean()
        if data.get('event_date') and data.get('submission_deadline'):
            if data['submission_deadline'] > data['event_date']:
                self.add_error('submission_deadline', 'Приём заявок должен завершиться к дате конференции.')
        return data


class UserForm(forms.ModelForm):
    organizer = forms.BooleanField(label='Организатор', required=False)

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'is_active']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial['organizer'] = self.instance.groups.filter(name=ORGANIZERS_GROUP).exists()

    def clean_organizer(self):
        value = self.cleaned_data['organizer']
        if not value and self.instance.organized_conferences.exists():
            raise forms.ValidationError('Сначала переназначьте конференции этого организатора.')
        return value

    def save(self):
        user = super().save()
        if self.cleaned_data['organizer']:
            group, _ = Group.objects.get_or_create(name=ORGANIZERS_GROUP)
            user.groups.add(group)
        else:
            user.groups.remove(*user.groups.filter(name=ORGANIZERS_GROUP))
        return user


class SectionForm(forms.ModelForm):
    class Meta:
        model = Section
        fields = ['conference', 'title']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields['conference'].disabled = True


AREAS = {
    'users': 'Пользователи', 'conferences': 'Конференции', 'sections': 'Секции',
    'submissions': 'Заявки', 'feedback': 'Обращения', 'statistics': 'Статистика',
    'history': 'Журнал действий',
}
EDITORS = {
    'users': UserForm, 'conferences': ConferenceForm, 'sections': SectionForm,
    'feedback': forms.modelform_factory(Feedback, fields=['is_read']),
}


def check_access(request, area):
    if not request.user.is_superuser:
        raise PermissionDenied
    if area not in AREAS:
        raise Http404


@never_cache
@login_required
def control(request, area):
    check_access(request, area)
    query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    rows = None
    if area == 'users':
        rows = User.objects.filter(Q(username__icontains=query) | Q(last_name__icontains=query)
                                   | Q(email__icontains=query)).order_by('username')
    elif area == 'conferences':
        rows = Conference.objects.filter(title__icontains=query)
    elif area == 'sections':
        rows = Section.objects.select_related('conference').filter(title__icontains=query)
    elif area == 'submissions':
        rows = Submission.objects.select_related('author', 'section__conference').filter(
            Q(title__icontains=query) | Q(author__username__icontains=query)).order_by('-created_at')
        if status in Submission.Status.values:
            rows = rows.filter(status=status)
    elif area == 'feedback':
        rows = Feedback.objects.filter(Q(subject__icontains=query) | Q(text__icontains=query))
    elif area == 'history':
        rows = LogEntry.objects.select_related('user').filter(
            Q(object_repr__icontains=query) | Q(user__username__icontains=query)).order_by('-action_time')
    context = {'area': area, 'title': AREAS[area], 'query': query, 'status': status,
               'choices': Submission.Status.choices, 'editable': area in EDITORS}
    if rows is not None:
        context['page'] = Paginator(rows, 20).get_page(request.GET.get('page'))
    else:
        counts = dict(Submission.objects.values_list('status').annotate(total=Count('pk')).order_by())
        context['totals'] = [(label, counts.get(key, 0)) for key, label in Submission.Status.choices]
        context['total'] = sum(counts.values())
        context['unread'] = Feedback.objects.filter(is_read=False).count()
    return render(request, 'accounts/control.html', context)


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def edit(request, area, pk=None):
    check_access(request, area)
    if area not in EDITORS or (not pk and area not in ('sections', 'conferences')):
        raise Http404
    editor = EDITORS[area]
    model = editor.Meta.model
    obj = get_object_or_404(model.objects.select_for_update(), pk=pk) if pk else None
    if area == 'users' and obj.is_superuser:
        raise PermissionDenied
    form = editor(request.POST if request.method == 'POST' else None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        saved = form.save()
        LogEntry.objects.create(user=request.user, content_type=ContentType.objects.get_for_model(saved),
                                object_id=str(saved.pk), object_repr=str(saved)[:200],
                                action_flag=CHANGE if pk else ADDITION, change_message=AREAS[area])
        messages.success(request, 'Изменения сохранены.')
        return redirect('accounts:control', area=area)
    return render(request, 'accounts/editor.html', {
        'form': form, 'title': AREAS[area], 'area': area, 'item': obj,
    })
