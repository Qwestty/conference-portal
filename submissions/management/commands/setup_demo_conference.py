from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.roles import Role, role_for

from ...models import Conference, Section


class Command(BaseCommand):
    help = 'Создаёт учебную конференцию и назначает выбранного организатора.'

    def add_arguments(self, parser):
        parser.add_argument('--organizer', required=True, help='Имя пользователя из группы «Организаторы».')

    @transaction.atomic
    def handle(self, *args, **options):
        users = get_user_model().objects
        organizer = users.filter(username=options['organizer'], is_active=True).first()
        if organizer is None or role_for(organizer) != Role.ORGANIZER:
            raise CommandError('Укажи существующего активного пользователя с ролью организатора.')

        conference, _ = Conference.objects.get_or_create(
            slug='demo-digital',
            defaults={'title': 'Учебная конференция по цифровым технологиям'},
        )
        for title in ['Информационные системы', 'Цифровая трансформация']:
            Section.objects.get_or_create(conference=conference, title=title)
        conference.organizers.add(organizer)
        self.stdout.write(self.style.SUCCESS(f'{conference.title}. Организатор: {organizer.get_username()}.'))
