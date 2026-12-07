from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from .models import Feedback
from .navigation import PORTAL_MENU
from .roles import ORGANIZERS_GROUP, Role


class AccountAccessTests(TestCase):
    password = 'Test-Only_9jBv!4kW'

    @classmethod
    def setUpTestData(cls):
        cls.participant = User.objects.create_user('participant-test', password=cls.password)
        cls.organizer = User.objects.create_user('organizer-test', password=cls.password)
        cls.organizer.groups.add(Group.objects.get(name=ORGANIZERS_GROUP))
        cls.administrator = User.objects.create_superuser('admin-test', password=cls.password)

    def test_registration_signs_user_in_as_participant(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'new-author',
                'password1': self.password,
                'password2': self.password,
                'is_superuser': 'true',
            },
            follow=True,
        )
        self.assertRedirects(response, reverse('accounts:participant'), status_code=302)
        account = User.objects.get(username='new-author')
        self.assertFalse(account.is_superuser)
        self.assertFalse(account.is_staff)
        self.assertTrue(account.check_password(self.password))
        self.assertContains(response, 'Кабинет участника')

    def test_duplicate_registration_keeps_existing_account(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': self.participant.username,
                'password1': self.password,
                'password2': self.password,
            },
        )
        self.assertFormError(response.context['form'], 'username', ['Пользователь с таким именем уже существует.'])
        self.assertEqual(User.objects.filter(username=self.participant.username).count(), 1)

    def test_each_login_redirects_to_the_correct_cabinet(self):
        for account, role in (
            (self.participant, Role.PARTICIPANT),
            (self.organizer, Role.ORGANIZER),
            (self.administrator, Role.ADMINISTRATOR),
        ):
            with self.subTest(role=role):
                self.client.logout()
                response = self.client.post(
                    reverse('accounts:login'),
                    {'username': account.username, 'password': self.password},
                    follow=True,
                )
                self.assertRedirects(response, reverse(f'accounts:{role.value}'))
                self.assertContains(response, account.username)

    def test_every_role_is_denied_access_to_other_cabinets(self):
        for account, role in (
            (self.participant, Role.PARTICIPANT),
            (self.organizer, Role.ORGANIZER),
            (self.administrator, Role.ADMINISTRATOR),
        ):
            self.client.force_login(account)
            for other_role in Role:
                if other_role != role:
                    with self.subTest(role=role, page=other_role):
                        response = self.client.get(reverse(f'accounts:{other_role.value}'))
                        self.assertContains(response, 'Доступ ограничен', status_code=403)

    def test_anonymous_visitor_is_sent_to_login(self):
        cabinet_url = reverse('accounts:organizer')
        login_url = reverse('accounts:login')
        self.assertRedirects(self.client.get(cabinet_url), f'{login_url}?next={cabinet_url}')

    def test_bad_password_displays_error(self):
        response = self.client.post(
            reverse('accounts:login'),
            {'username': self.organizer.username, 'password': 'incorrect'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].non_field_errors())
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout_requires_post_and_ends_the_session(self):
        self.client.force_login(self.participant)
        logout_url = reverse('accounts:logout')
        cabinet_url = reverse('accounts:participant')
        self.assertEqual(self.client.get(logout_url).status_code, 405)
        self.assertEqual(self.client.get(cabinet_url).status_code, 200)
        self.assertRedirects(self.client.post(logout_url), reverse('accounts:home'))
        self.assertRedirects(
            self.client.get(cabinet_url),
            f"{reverse('accounts:login')}?next={cabinet_url}",
        )


class PublicPagesTests(TestCase):
    def test_guest_can_use_all_menu_items(self):
        routes = [reverse(route) for route, _ in PORTAL_MENU]
        self.assertEqual(len(set(routes)), 10)
        for route in routes:
            with self.subTest(route=route):
                response = self.client.get(route)
                self.assertContains(response, 'aria-label="Разделы портала"')
                self.assertContains(response, 'aria-label="Путь к странице"')
                self.assertContains(response, 'Курчанов Иван Сергеевич')
                self.assertContains(response, f'href="{route}" aria-current="page"')

    def test_feedback_requires_valid_fields_and_is_only_visible_to_admin(self):
        contacts_url = reverse('accounts:contacts')
        data = {
            'name': 'Учебный участник',
            'email': 'test@example.invalid',
            'subject': 'Вопрос о регистрации',
            'text': 'Как изменить имя в учётной записи?',
        }
        self.assertEqual(self.client.post(contacts_url, {**data, 'email': 'без-адреса'}).status_code, 200)
        self.assertFalse(Feedback.objects.exists())
        self.assertRedirects(self.client.post(contacts_url, data), contacts_url)
        self.assertEqual(Feedback.objects.get().text, data['text'])

        inbox = reverse('admin:accounts_feedback_changelist')
        self.client.force_login(User.objects.create_user(username='guest'))
        self.assertEqual(self.client.get(inbox).status_code, 302)
        self.client.force_login(User.objects.create_superuser(username='moderator'))
        self.assertContains(self.client.get(inbox), data['subject'])
