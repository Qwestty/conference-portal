from django import forms
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from submissions.models import Conference, ProgramEntry, Section, Submission

from .models import Feedback


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = Feedback
        fields = ['name', 'email', 'subject', 'text']
        widgets = {
            'name': forms.TextInput(attrs={'autocomplete': 'name'}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
            'text': forms.Textarea(attrs={'rows': 5}),
        }


@require_safe
def conferences(request):
    return render(request, 'accounts/conferences.html', {
        'page_title': 'Конференции',
        'conferences': Conference.objects.all(),
    })


@require_safe
def sections(request):
    return render(request, 'accounts/sections.html', {
        'page_title': 'Секции',
        'sections': Section.objects.select_related('conference').order_by('conference__title', 'conference_id', 'title'),
    })


@require_safe
def dates(request):
    return render(request, 'accounts/dates.html', {
        'page_title': 'Сроки участия',
        'conferences': Conference.objects.all().order_by('event_date', 'title'),
    })


@require_safe
def program(request):
    entries = ProgramEntry.objects.filter(
        is_published=True, submission__status=Submission.Status.ACCEPTED,
    ).select_related('submission__section__conference')
    return render(request, 'accounts/program.html', {
        'page_title': 'Программа конференций',
        'entries': entries,
    })


@require_http_methods(['GET', 'POST'])
def contacts(request):
    form = FeedbackForm(request.POST if request.method == 'POST' else None)
    if form.is_bound and form.is_valid():
        form.save()
        messages.success(request, 'Обращение передано администратору.')
        return redirect('accounts:contacts')

    return render(request, 'accounts/contacts.html', {
        'page_title': 'Контакты',
        'form': form,
    })
