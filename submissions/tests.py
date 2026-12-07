from io import BytesIO, StringIO
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils.timezone import localtime
from openpyxl import load_workbook

from accounts.roles import ORGANIZERS_GROUP

from .models import Conference, Notification, ProgramEntry, Section, Submission


class SubmissionWorkflowTests(TestCase):
    pdf_content = b'%PDF-1.4\n%%EOF\n'

    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(username='author')
        cls.other_author = User.objects.create_user(username='another-author')
        cls.organizer = User.objects.create_user(username='organizer')
        cls.other_organizer = User.objects.create_user(username='another-organizer')
        organizers = Group.objects.get(name=ORGANIZERS_GROUP)
        organizers.user_set.add(cls.organizer, cls.other_organizer)

        cls.conference = Conference.objects.create(title='Учебная конференция', slug='test')
        cls.conference.organizers.add(cls.organizer)
        cls.section = Section.objects.create(conference=cls.conference, title='Информационные системы')
        other_conference = Conference.objects.create(title='Другой проект', slug='other')
        other_conference.organizers.add(cls.other_organizer)

    def setUp(self):
        media = self.enterContext(TemporaryDirectory())
        self.enterContext(self.settings(MEDIA_ROOT=media))

    def submit(self, name='conference.pdf', content=None):
        if content is None:
            content = self.pdf_content
        return self.client.post(reverse('submissions:create'), {
            'section': self.section.pk,
            'title': 'Тема доклада',
            'abstract': 'Аннотация для проверки подачи.',
            'attachment': SimpleUploadedFile(name, content),
            'author': self.other_author.pk,
        })

    def test_participant_submits_and_assigned_organizer_downloads(self):
        self.client.force_login(self.author)
        response = self.submit()
        submission = Submission.objects.get()
        detail_url = reverse('submissions:detail', args=[submission.pk])
        self.assertRedirects(response, detail_url)
        self.assertEqual(submission.author, self.author)
        self.assertContains(self.client.get(detail_url), 'Подана')
        self.assertContains(self.client.get(reverse('submissions:list')), submission.title)

        self.client.force_login(self.organizer)
        self.assertContains(self.client.get(reverse('submissions:notifications')), 'Подана новая заявка')
        self.assertContains(self.client.get(reverse('submissions:list')), submission.title)
        self.assertContains(self.client.get(detail_url), self.author.username)
        download = self.client.get(reverse('submissions:download', args=[submission.pk]))
        self.assertEqual(download.status_code, 200)
        self.assertEqual(download['Content-Disposition'], 'attachment; filename="conference.pdf"')
        self.assertEqual(b''.join(download.streaming_content), self.pdf_content)
        download.close()

    def test_other_participants_and_organizers_cannot_get_details_or_files(self):
        self.client.force_login(self.author)
        self.submit()
        submission = Submission.objects.get()
        for user in (self.other_author, self.other_organizer):
            with self.subTest(user=user):
                self.client.force_login(user)
                self.assertNotContains(self.client.get(reverse('submissions:list')), submission.title)
                for route in ['submissions:detail', 'submissions:download']:
                    response = self.client.get(reverse(route, args=[submission.pk]))
                    self.assertEqual(response.status_code, 404)

    def test_anonymous_cannot_open_forms_and_organizer_cannot_submit(self):
        form_url = reverse('submissions:create')
        self.assertEqual(self.client.get(form_url).status_code, 302)
        self.client.force_login(self.organizer)
        self.assertEqual(self.submit().status_code, 403)
        self.assertFalse(Submission.objects.exists())

    def test_form_accepts_docx_and_rejects_wrong_file_types(self):
        self.client.force_login(self.author)
        for name, content in (
            ('test.txt', self.pdf_content),
            ('test.pdf', b'not a PDF'),
            ('test.docx', b'not a ZIP archive'),
        ):
            with self.subTest(name=name):
                response = self.submit(name, content)
                self.assertContains(response, 'Выбери корректный файл PDF или DOCX.')
        self.assertFalse(Submission.objects.exists())

        docx = BytesIO()
        with ZipFile(docx, 'w') as archive:
            archive.writestr('[Content_Types].xml', '<Types/>')
            archive.writestr('word/document.xml', '<document/>')
        self.assertEqual(self.submit('report.docx', docx.getvalue()).status_code, 302)
        self.assertEqual(Submission.objects.get().attachment_name, 'report.docx')

    def test_demo_setup_can_be_run_twice(self):
        for _ in range(2):
            call_command('setup_demo_conference', organizer=self.organizer.username, stdout=StringIO())
        conference = Conference.objects.get(slug='demo-digital')
        self.assertEqual(conference.sections.count(), 2)
        self.assertEqual(list(conference.organizers.all()), [self.organizer])

    def test_return_resubmit_and_accept_keeps_both_documents_and_reviews(self):
        self.client.force_login(self.author)
        self.assertEqual(self.submit().status_code, 302)
        submission = Submission.objects.get()
        args = [submission.pk]
        detail = reverse('submissions:detail', args=args)
        review = reverse('submissions:review', args=args)
        revise = reverse('submissions:revise', args=args)

        self.client.force_login(self.organizer)
        self.assertContains(self.client.get(detail), 'Рассмотреть заявку')
        self.assertRedirects(self.client.post(review, {
            'version': 1, 'decision': 'revision', 'comment': 'Добавь результаты эксперимента.',
        }), detail)

        self.client.force_login(self.author)
        self.assertContains(self.client.get(reverse('submissions:notifications')), 'На доработке')
        self.assertContains(self.client.get(detail), 'Добавь результаты эксперимента.')
        updated_pdf = b'%PDF-1.4\nRevised\n%%EOF\n'
        self.assertRedirects(self.client.post(revise, {
            'version': 1, 'attachment': SimpleUploadedFile('updated.pdf', updated_pdf),
        }), detail)
        submission.refresh_from_db()
        self.assertEqual((submission.status, submission.version), (Submission.Status.SUBMITTED, 2))
        self.assertContains(self.client.get(detail), 'Версия 2')
        self.assertContains(self.client.get(detail), 'Скачать conference.pdf')

        for route, expected_bytes in (
            (reverse('submissions:download', args=args), updated_pdf),
            (reverse('submissions:download-version', args=[*args, 1]), self.pdf_content),
        ):
            download = self.client.get(route)
            self.assertEqual(b''.join(download.streaming_content), expected_bytes)
            download.close()

        self.client.force_login(self.organizer)
        self.assertContains(self.client.get(reverse('submissions:notifications')), 'Участник загрузил исправленный доклад')
        self.assertEqual(self.client.post(review, {'version': 1, 'decision': 'accepted'}).status_code, 409)
        self.assertRedirects(self.client.post(review, {'version': 2, 'decision': 'accepted'}), detail)
        submission.refresh_from_db()
        self.assertEqual(submission.status, Submission.Status.ACCEPTED)
        self.assertEqual(list(submission.reviews.values_list('version', flat=True)), [2, 1])
        self.assertEqual(Notification.objects.filter(recipient=self.author, submission=submission).count(), 2)

    def test_review_requires_reason_and_only_the_assigned_organizer_can_submit_it(self):
        self.client.force_login(self.author)
        self.submit()
        submission = Submission.objects.get()
        review = reverse('submissions:review', args=[submission.pk])
        reject = {'version': 1, 'decision': 'rejected'}
        self.assertEqual(self.client.post(review, reject).status_code, 403)

        self.client.force_login(self.other_organizer)
        self.assertEqual(self.client.post(review, reject).status_code, 404)

        self.client.force_login(self.organizer)
        invalid = self.client.post(review, reject)
        self.assertContains(invalid, 'Напиши причину решения для участника.')
        self.assertFalse(submission.reviews.exists())
        self.assertEqual(self.client.post(review, {**reject, 'comment': 'Доклад подан не в ту секцию.'}).status_code, 302)
        self.assertEqual(self.client.post(review, {**reject, 'comment': 'Повторное решение.'}).status_code, 409)
        submission.refresh_from_db()
        self.assertEqual(submission.status, Submission.Status.REJECTED)
        self.assertEqual(submission.reviews.count(), 1)

    def test_only_the_owner_can_resubmit_or_download_a_previous_version(self):
        self.client.force_login(self.author)
        self.submit()
        submission = Submission.objects.get()
        args = [submission.pk]
        self.client.force_login(self.organizer)
        self.client.post(reverse('submissions:review', args=args), {
            'version': 1, 'decision': 'revision', 'comment': 'Уточни аннотацию в файле.',
        })
        revise = reverse('submissions:revise', args=args)
        self.assertEqual(self.client.post(revise).status_code, 403)
        self.client.force_login(self.other_author)
        self.assertEqual(self.client.post(revise).status_code, 404)
        self.client.force_login(self.author)
        self.assertEqual(self.client.post(revise, {
            'version': 1, 'attachment': SimpleUploadedFile('updated.pdf', self.pdf_content),
        }).status_code, 302)
        previous = reverse('submissions:download-version', args=[*args, 1])
        for user in (self.other_organizer, self.other_author):
            with self.subTest(user=user):
                self.client.force_login(user)
                self.assertEqual(self.client.get(previous).status_code, 404)

    def test_messages_and_notifications_follow_submission_permissions(self):
        self.client.force_login(self.author)
        self.submit()
        submission = Submission.objects.get()
        thread = reverse('submissions:conversation', args=[submission.pk])
        inbox = reverse('submissions:notifications')
        text = 'Можно ли уточнить продолжительность выступления?'
        self.assertRedirects(self.client.post(thread, {'text': text}), thread)
        self.assertEqual(submission.messages.get().author, self.author)

        for outsider in (self.other_author, self.other_organizer):
            self.client.force_login(outsider)
            self.assertEqual(self.client.get(thread).status_code, 404)
            self.assertEqual(self.client.post(thread, {'text': 'Тест'}).status_code, 404)
            self.assertNotContains(self.client.get(inbox), submission.title)

        self.client.force_login(self.organizer)
        self.assertContains(self.client.get(thread), text)
        self.assertContains(self.client.get(inbox), 'Сообщение от участника')
        self.assertRedirects(self.client.post(inbox), inbox)
        self.assertFalse(Notification.objects.filter(recipient=self.organizer, is_read=False).exists())
        self.assertRedirects(self.client.post(thread, {'text': 'На доклад отводится десять минут.'}), thread)

        self.client.force_login(self.author)
        self.assertContains(self.client.get(inbox), 'Сообщение от организатора')
        self.assertContains(self.client.get(thread), 'На доклад отводится десять минут.')

    def test_only_assigned_organizer_can_publish_accepted_submission(self):
        self.client.force_login(self.author)
        self.submit()
        submission = Submission.objects.get()
        edit_url = reverse('submissions:edit-program', args=[submission.pk])
        manage_url = reverse('submissions:manage-program')
        public_program = reverse('accounts:program')
        data = {'starts_at': '2027-02-18T10:30', 'room': 'Аудитория 203'}

        self.assertEqual(self.client.post(edit_url, data).status_code, 403)
        self.client.force_login(self.organizer)
        self.assertEqual(self.client.post(edit_url, data).status_code, 404)
        submission.status = Submission.Status.ACCEPTED
        submission.save(update_fields=['status'])
        self.client.force_login(self.other_organizer)
        self.assertEqual(self.client.post(edit_url, data).status_code, 404)

        self.client.force_login(self.organizer)
        self.assertRedirects(self.client.post(edit_url, data), manage_url)
        self.assertNotContains(self.client.get(public_program), submission.title)
        self.assertRedirects(self.client.post(edit_url, {**data, 'is_published': 'on'}), manage_url)
        self.assertEqual(ProgramEntry.objects.count(), 1)
        self.client.logout()
        self.assertContains(self.client.get(public_program), submission.title)

        personal_program = reverse('submissions:my-program')
        self.client.force_login(self.other_author)
        self.assertNotContains(self.client.get(personal_program), submission.title)
        self.client.force_login(self.author)
        self.assertContains(self.client.get(personal_program), 'Аудитория 203')

    def test_excel_report_contains_only_selected_conference_and_status(self):
        self.client.force_login(self.author)
        self.submit()
        submission = Submission.objects.get()
        submission.title = '=1+2'
        submission.save(update_fields=['title'])
        reports = reverse('submissions:reports')
        data = {'conference': self.conference.pk, 'status': Submission.Status.SUBMITTED}
        self.assertEqual(self.client.get(reports, data).status_code, 403)
        self.client.force_login(self.other_organizer)
        self.assertFalse(self.client.get(reports, data).streaming)

        self.client.force_login(self.organizer)
        response = self.client.get(reports, data)
        self.assertEqual(response.status_code, 200)
        self.assertIn('.xlsx', response['Content-Disposition'])
        workbook = load_workbook(BytesIO(b''.join(response.streaming_content)))
        self.assertEqual(workbook.active['C2'].value, '=1+2')
        self.assertEqual(workbook.active['C2'].data_type, 's')
        self.assertEqual(workbook.active['G2'].value, localtime(submission.created_at).strftime('%d.%m.%Y %H:%M'))
        self.assertEqual(workbook.active.max_row, 2)
        workbook.close()
        response.close()

        other_status = self.client.get(reports, {**data, 'status': Submission.Status.REJECTED})
        workbook = load_workbook(BytesIO(b''.join(other_status.streaming_content)))
        self.assertEqual(workbook.active.max_row, 1)
        workbook.close()
        other_status.close()
