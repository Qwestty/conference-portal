from django.db import DatabaseError, transaction

from .models import Submission, SubmissionReview, SubmissionRevision


class SubmissionChanged(Exception):
    pass


@transaction.atomic
def record_review(submissions, submission, organizer, *, decision, comment, version):
    # Условие на статус и версию защищает от повторного решения из старой вкладки.
    pending = submissions.filter(pk=submission.pk, status=Submission.Status.SUBMITTED, version=version)
    if not pending.update(status=decision):
        raise SubmissionChanged
    SubmissionReview.objects.create(
        submission=submission,
        organizer=organizer,
        decision=decision,
        comment=comment,
        version=version,
    )


def resubmit_file(submissions, submission, *, attachment, version):
    if submission.status != Submission.Status.REVISION or submission.version != version:
        raise SubmissionChanged

    previous = SubmissionRevision(
        submission=submission,
        version=version,
        attachment=submission.attachment.name,
        attachment_name=submission.attachment_name,
    )
    submission.attachment.save(attachment.name, attachment, save=False)
    try:
        with transaction.atomic():
            pending = submissions.filter(pk=submission.pk, status=Submission.Status.REVISION, version=version)
            if not pending.update(
                status=Submission.Status.SUBMITTED,
                version=version + 1,
                attachment=submission.attachment.name,
                attachment_name=attachment.name,
            ):
                raise SubmissionChanged
            previous.save()
    except (DatabaseError, SubmissionChanged):
        submission.attachment.delete(save=False)
        raise
