from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import localtime
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font

from accounts.roles import Role, role_for

from .forms import ProgramEntryForm, ReportForm
from .models import Conference, ProgramEntry, Submission
from .views import accessible_submissions


def accepted_for_organizer(user):
    if role_for(user) != Role.ORGANIZER:
        raise PermissionDenied
    return accessible_submissions(user, Role.ORGANIZER).filter(status=Submission.Status.ACCEPTED)


@never_cache
@login_required
@require_safe
def my_program(request):
    if role_for(request.user) != Role.PARTICIPANT:
        raise PermissionDenied

    entries = ProgramEntry.objects.filter(
        submission__author=request.user,
        submission__status=Submission.Status.ACCEPTED,
        is_published=True,
    ).select_related('submission__section__conference')
    return render(request, 'accounts/program.html', {
        'page_title': 'Мои выступления',
        'entries': entries,
        'personal_program': True,
    })


@never_cache
@login_required
@require_safe
def manage_program(request):
    accepted = accepted_for_organizer(request.user).select_related('program_entry').order_by(
        'section__conference__title', 'section__title', 'title',
    )
    return render(request, 'submissions/manage_program.html', {'submissions': accepted})


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def edit_program(request, pk):
    submissions = accepted_for_organizer(request.user).select_related('program_entry')
    submission = get_object_or_404(submissions, pk=pk)
    entry = getattr(submission, 'program_entry', None)
    form = ProgramEntryForm(request.POST if request.method == 'POST' else None, instance=entry)

    if form.is_bound and form.is_valid():
        ProgramEntry.objects.update_or_create(submission=submission, defaults=form.cleaned_data)
        messages.success(request, 'Изменения в программе сохранены.')
        return redirect('submissions:manage-program')

    return render(request, 'submissions/edit_program.html', {
        'form': form,
        'submission': submission,
    })


def workbook_for(submissions):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Заявки'
    sheet.append(['№', 'Секция', 'Доклад', 'Участник', 'Статус', 'Версия', 'Подано'])
    sheet.freeze_panes = 'A2'
    for cell in sheet[1]:
        cell.font = Font(bold=True)

    for column, width in {'A': 9, 'B': 37, 'C': 55, 'D': 24, 'E': 21, 'F': 10, 'G': 21}.items():
        sheet.column_dimensions[column].width = width

    for submission in submissions.iterator():
        sheet.append([
            submission.pk,
            ILLEGAL_CHARACTERS_RE.sub('', submission.section.title),
            ILLEGAL_CHARACTERS_RE.sub('', submission.title),
            submission.author.get_username(),
            submission.get_status_display(),
            submission.version,
            localtime(submission.created_at).strftime('%d.%m.%Y %H:%M'),
        ])
        for cell in sheet[sheet.max_row]:
            if isinstance(cell.value, str):
                cell.data_type = 's'

    sheet.auto_filter.ref = sheet.dimensions
    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    return buffer


@never_cache
@login_required
@require_safe
def reports(request):
    if role_for(request.user) != Role.ORGANIZER:
        raise PermissionDenied

    conferences = Conference.objects.filter(organizers=request.user)
    form = ReportForm(request.GET if request.GET else None, conferences=conferences)
    if form.is_bound and form.is_valid():
        conference = form.cleaned_data['conference']
        submissions = accessible_submissions(request.user, Role.ORGANIZER).filter(
            section__conference=conference,
        )
        status = form.cleaned_data['status']
        if status:
            submissions = submissions.filter(status=status)
        return FileResponse(
            workbook_for(submissions),
            as_attachment=True,
            filename=f'zayavki-{conference.slug}.xlsx',
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )

    return render(request, 'submissions/reports.html', {'form': form})
