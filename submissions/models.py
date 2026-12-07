from uuid import uuid4

from django.conf import settings
from django.db import models


def submission_attachment_path(instance, filename):
    # Исходное имя используется только при скачивании участником или организатором.
    return f'submissions/{uuid4().hex}'


class Conference(models.Model):
    title = models.CharField('Название', max_length=200)
    slug = models.SlugField('Краткий идентификатор', max_length=80, unique=True)
    description = models.TextField('Описание', max_length=2000, blank=True)
    submission_deadline = models.DateField('Срок подачи докладов', null=True, blank=True)
    event_date = models.DateField('Дата конференции', null=True, blank=True)
    organizers = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        verbose_name='Организаторы',
        related_name='organized_conferences',
        blank=True,
    )

    class Meta:
        ordering = ['title', 'pk']
        verbose_name = 'конференция'
        verbose_name_plural = 'конференции'

    def __str__(self):
        return self.title


class Section(models.Model):
    conference = models.ForeignKey(
        Conference,
        verbose_name='Конференция',
        related_name='sections',
        on_delete=models.PROTECT,
    )
    title = models.CharField('Название', max_length=180)

    class Meta:
        ordering = ['conference__title', 'title', 'pk']
        constraints = [
            models.UniqueConstraint(fields=['conference', 'title'], name='unique_conference_section_title'),
        ]
        verbose_name = 'секция'
        verbose_name_plural = 'секции'

    def __str__(self):
        return f'{self.conference.title} — {self.title}'


class Submission(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = 'submitted', 'Подана'
        REVISION = 'revision', 'На доработке'
        ACCEPTED = 'accepted', 'Принята'
        REJECTED = 'rejected', 'Отклонена'

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name='Участник',
        related_name='conference_submissions',
        on_delete=models.PROTECT,
    )
    section = models.ForeignKey(
        Section,
        verbose_name='Секция',
        related_name='submissions',
        on_delete=models.PROTECT,
    )
    title = models.CharField('Название доклада', max_length=200)
    abstract = models.TextField('Аннотация', max_length=2000)
    attachment = models.FileField('Файл доклада', upload_to=submission_attachment_path)
    attachment_name = models.CharField('Исходное имя файла', max_length=255)
    status = models.CharField('Статус', max_length=20, choices=Status.choices, default=Status.SUBMITTED)
    version = models.PositiveIntegerField('Версия доклада', default=1)
    created_at = models.DateTimeField('Время подачи', auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-pk']
        verbose_name = 'заявка'
        verbose_name_plural = 'заявки'

    def __str__(self):
        return self.title


class SubmissionReview(models.Model):
    submission = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name='reviews')
    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    version = models.PositiveIntegerField()
    decision = models.CharField(max_length=20, choices=Submission.Status.choices)
    comment = models.TextField(max_length=2000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-version']
        constraints = [
            models.UniqueConstraint(fields=['submission', 'version'], name='one_review_per_submission_version'),
        ]


class SubmissionRevision(models.Model):
    submission = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name='previous_versions')
    version = models.PositiveIntegerField()
    attachment = models.FileField(upload_to=submission_attachment_path)
    attachment_name = models.CharField(max_length=255)

    class Meta:
        ordering = ['-version']
        constraints = [
            models.UniqueConstraint(fields=['submission', 'version'], name='unique_submission_revision_version'),
        ]


class ProgramEntry(models.Model):
    submission = models.OneToOneField(
        Submission, on_delete=models.CASCADE, related_name='program_entry',
    )
    starts_at = models.DateTimeField('Время выступления')
    room = models.CharField('Аудитория или площадка', max_length=160)
    is_published = models.BooleanField('Показать в открытой программе', default=False)

    class Meta:
        ordering = ['starts_at', 'pk']


class SubmissionMessage(models.Model):
    submission = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name='messages')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    text = models.TextField('Сообщение', max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'pk']


class Notification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='portal_notifications',
    )
    submission = models.ForeignKey(Submission, on_delete=models.CASCADE)
    text = models.CharField(max_length=200)
    opens_conversation = models.BooleanField(default=False)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-pk']
