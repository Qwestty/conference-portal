from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from submissions.models import Conference
from .models import Feedback, Profile
from .workspace import AREAS


class WorkspaceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser('chief')
        cls.member = User.objects.create_user('reader', password='OldKey-78340')

    def test_control_permissions(self):
        for area in AREAS:
            url = reverse('accounts:control', args=[area])
            self.client.force_login(self.member)
            self.assertEqual(self.client.get(url).status_code, 403)
            self.client.force_login(self.admin)
            self.assertContains(self.client.get(url), AREAS[area])

    def test_profile_cannot_grant_access(self):
        self.client.force_login(self.member)
        url = reverse('accounts:profile')
        self.assertContains(self.client.get(url), 'Изменить пароль')
        for group in ['A', 'B']:
            self.assertRedirects(self.client.post(url, {
                'study_group': group, 'first_name': 'Иван', 'is_superuser': 'on',
            }), url)
        self.member.refresh_from_db()
        self.assertFalse(self.member.is_superuser)
        self.assertEqual(self.member.first_name, 'Иван')
        self.assertEqual(Profile.objects.get(user=self.member).study_group, 'B')

    def test_password_preserves_session(self):
        self.client.login(username='reader', password='OldKey-78340')
        response = self.client.post(reverse('accounts:password'), {
            'old_password': 'OldKey-78340', 'new_password1': 'Changed-358749!',
            'new_password2': 'Changed-358749!',
        })
        self.assertRedirects(response, reverse('accounts:profile'))
        self.assertTrue(self.client.login(username='reader', password='Changed-358749!'))

    def test_admin_workflow(self):
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse('accounts:administrator')), 'Журнал действий')
        for area, data in [
            ('conferences', {'title': 'Форум', 'slug': 'forum'}),
            ('sections', {'title': 'ИТ'}),
        ]:
            if area == 'sections':
                data['conference'] = Conference.objects.get().pk
            response = self.client.post(reverse('accounts:new', args=[area]), data)
            self.assertRedirects(response, reverse('accounts:control', args=[area]))
        self.assertContains(self.client.get(reverse('accounts:control', args=['history'])), 'Форум')
        message = Feedback.objects.create(name='Иван', subject='Заявка', text='Вопрос')
        url = reverse('accounts:edit', args=['feedback', message.pk])
        self.assertContains(self.client.get(url), 'Вопрос')
        self.client.post(url, {'is_read': 'on'})
        message.refresh_from_db()
        self.assertTrue(message.is_read)
        self.assertEqual(self.client.post(reverse('accounts:edit', args=['users', self.admin.pk])).status_code, 403)
