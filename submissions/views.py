from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import DatabaseError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_safe

from accounts.roles import Role, role_for

from .forms import ReviewForm, RevisionForm, SubmissionForm
from .models import Submission
from .services import SubmissionChanged, record_review, resubmit_file


def accessible_submissions(user, role):
    submissions = Submission.objects.select_related('author', 'section__conference')

    if role == Role.PARTICIPANT:
        return submissions.filter(author=user)

    if role == Role.ORGANIZER:
        return submissions.filter(section__conference__organizers=user)

    raise PermissionDenied


@never_cache
@login_required
@require_safe
def submission_list(request):
    role = role_for(request.user)
    return render(request, 'submissions/list.html', {
        'role': role,
        'submissions': accessible_submissions(request.user, role),
        'submission_statuses': Submission.Status.choices,
    })


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def create_submission(request):
    if role_for(request.user) != Role.PARTICIPANT:
        raise PermissionDenied

    if request.method == 'POST':
        form = SubmissionForm(request.POST, request.FILES)
    else:
        form = SubmissionForm()

    if form.is_bound and form.is_valid():
        submission = form.save(commit=False)
        submission.author = request.user

        attachment = form.cleaned_data['attachment']
        submission.attachment_name = attachment.name
        submission.attachment.save(attachment.name, attachment, save=False)

        try:
            submission.save()
        except DatabaseError:
            submission.attachment.delete(save=False)
            raise

        return redirect('submissions:detail', pk=submission.pk)

    return render(request, 'submissions/create.html', {
        'form': form,
        'has_sections': form.has_sections,
    })


def render_detail(request, submission, role, *, review_form=None, revision_form=None, status=200):
    initial = {'version': submission.version}
    if review_form is None and role == Role.ORGANIZER and submission.status == Submission.Status.SUBMITTED:
        review_form = ReviewForm(initial=initial)
    if revision_form is None and role == Role.PARTICIPANT and submission.status == Submission.Status.REVISION:
        revision_form = RevisionForm(initial=initial)

    return render(request, 'submissions/detail.html', {
        'submission': submission,
        'role': role,
        'reviews': submission.reviews.select_related('organizer'),
        'previous_versions': submission.previous_versions.all(),
        'review_form': review_form,
        'revision_form': revision_form,
        'submission_changed': status == 409,
    }, status=status)


@never_cache
@login_required
@require_safe
def submission_detail(request, pk):
    role = role_for(request.user)
    submission = get_object_or_404(accessible_submissions(request.user, role), pk=pk)
    return render_detail(request, submission, role)


@never_cache
@login_required
@require_http_methods(['POST'])
def review_submission(request, pk):
    role = role_for(request.user)
    if role != Role.ORGANIZER:
        raise PermissionDenied

    submissions = accessible_submissions(request.user, role)
    submission = get_object_or_404(submissions, pk=pk)
    if submission.status != Submission.Status.SUBMITTED:
        return render_detail(request, submission, role, status=409)

    form = ReviewForm(request.POST)
    if not form.is_valid():
        return render_detail(request, submission, role, review_form=form)

    fields = form.cleaned_data
    try:
        record_review(
            submissions,
            submission,
            request.user,
            decision=fields['decision'],
            comment=fields['comment'],
            version=fields['version'],
        )
    except SubmissionChanged:
        current_submission = get_object_or_404(submissions, pk=pk)
        return render_detail(request, current_submission, role, status=409)

    return redirect('submissions:detail', pk=pk)


@never_cache
@login_required
@require_http_methods(['POST'])
def revise_submission(request, pk):
    role = role_for(request.user)
    if role != Role.PARTICIPANT:
        raise PermissionDenied

    submissions = accessible_submissions(request.user, role)
    submission = get_object_or_404(submissions, pk=pk)
    if submission.status != Submission.Status.REVISION:
        return render_detail(request, submission, role, status=409)

    form = RevisionForm(request.POST, request.FILES)
    if not form.is_valid():
        return render_detail(request, submission, role, revision_form=form)

    fields = form.cleaned_data
    try:
        resubmit_file(
            submissions,
            submission,
            attachment=fields['attachment'],
            version=fields['version'],
        )
    except SubmissionChanged:
        current_submission = get_object_or_404(submissions, pk=pk)
        return render_detail(request, current_submission, role, status=409)

    return redirect('submissions:detail', pk=pk)


@never_cache
@login_required
@require_safe
def download_attachment(request, pk, version=None):
    role = role_for(request.user)
    submission = get_object_or_404(accessible_submissions(request.user, role), pk=pk)
    document = submission
    if version is not None:
        document = get_object_or_404(submission.previous_versions, version=version)
    try:
        attachment = document.attachment.open('rb')
    except FileNotFoundError as error:
        raise Http404('Файл доклада не найден.') from error
    response = FileResponse(
        attachment,
        as_attachment=True,
        filename=document.attachment_name,
        content_type='application/octet-stream',
    )
    response['X-Content-Type-Options'] = 'nosniff'
    return response
