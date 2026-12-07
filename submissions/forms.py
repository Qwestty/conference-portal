from pathlib import PurePath
from zipfile import BadZipFile, ZipFile

from django import forms

from .models import Conference, ProgramEntry, Section, Submission, SubmissionMessage


MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024
ATTACHMENT_HELP = 'PDF или DOCX, до 10 МБ.'


def validate_attachment(attachment):
    if attachment.size > MAX_ATTACHMENT_BYTES:
        raise forms.ValidationError('Размер файла должен быть не больше 10 МБ.')

    extension = PurePath(attachment.name).suffix.lower()
    try:
        if extension == '.pdf' and attachment.read(5) == b'%PDF-':
            return
        if extension == '.docx':
            with ZipFile(attachment) as document:
                if {'[Content_Types].xml', 'word/document.xml'}.issubset(document.namelist()):
                    return
    except (BadZipFile, UnicodeError):
        pass
    finally:
        attachment.seek(0)

    raise forms.ValidationError('Выбери корректный файл PDF или DOCX.')


class SubmissionForm(forms.ModelForm):
    class Meta:
        model = Submission
        fields = ['section', 'title', 'abstract', 'attachment']
        widgets = {
            'abstract': forms.Textarea(attrs={'rows': 4}),
            'attachment': forms.FileInput(attrs={'accept': '.pdf,.docx'}),
        }
        help_texts = {'attachment': ATTACHMENT_HELP}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        section_field = self.fields['section']
        section_field.queryset = Section.objects.select_related('conference')

        choices_by_conference = {}
        for section in section_field.queryset:
            conference_id = section.conference_id
            if conference_id not in choices_by_conference:
                choices_by_conference[conference_id] = (section.conference.title, [])

            _, section_choices = choices_by_conference[conference_id]
            section_choices.append((section.pk, section.title))

        section_field.widget.choices = [('', 'Выбери секцию'), *choices_by_conference.values()]
        self.has_sections = bool(choices_by_conference)
        self.fields['attachment'].validators.append(validate_attachment)


class VersionForm(forms.Form):
    version = forms.IntegerField(min_value=1, widget=forms.HiddenInput)


class ReviewForm(VersionForm):
    decision = forms.ChoiceField(
        label='Решение',
        choices=[
            ('', 'Выбери решение'),
            (Submission.Status.ACCEPTED, 'Принять заявку'),
            (Submission.Status.REVISION, 'Вернуть на доработку'),
            (Submission.Status.REJECTED, 'Отклонить заявку'),
        ],
    )
    comment = forms.CharField(
        label='Комментарий участнику',
        required=False,
        max_length=2000,
        widget=forms.Textarea(attrs={'rows': 3}),
        help_text='Укажи причину при возврате на доработку или отклонении.',
    )

    def clean(self):
        fields = super().clean()
        decision_needs_comment = fields.get('decision') in (Submission.Status.REVISION, Submission.Status.REJECTED)

        if decision_needs_comment and fields.get('comment') == '':
            self.add_error('comment', 'Напиши причину решения для участника.')

        return fields


class RevisionForm(VersionForm):
    attachment = forms.FileField(
        label='Исправленный файл',
        help_text=ATTACHMENT_HELP,
        validators=[validate_attachment],
        widget=forms.FileInput(attrs={'accept': '.pdf,.docx'}),
    )


class SubmissionMessageForm(forms.ModelForm):
    class Meta:
        model = SubmissionMessage
        fields = ['text']
        widgets = {'text': forms.Textarea(attrs={'rows': 4})}


class ProgramEntryForm(forms.ModelForm):
    class Meta:
        model = ProgramEntry
        fields = ['starts_at', 'room', 'is_published']
        widgets = {
            'starts_at': forms.DateTimeInput(format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'}),
        }
        help_texts = {'starts_at': 'Укажи время по Москве.'}


class ReportForm(forms.Form):
    conference = forms.ModelChoiceField(label='Конференция', queryset=Conference.objects.none())
    status = forms.ChoiceField(
        label='Статус заявки',
        choices=[('', 'Все статусы'), *Submission.Status.choices],
        required=False,
    )

    def __init__(self, *args, conferences, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['conference'].queryset = conferences
