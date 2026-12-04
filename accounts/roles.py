from django.db import models


ORGANIZERS_GROUP = 'Организаторы'


class Role(models.TextChoices):
    PARTICIPANT = 'participant', 'Участник'
    ORGANIZER = 'organizer', 'Организатор'
    ADMINISTRATOR = 'administrator', 'Администратор'


def role_for(user):
    # Роль определяется по данным учётной записи после проверки входа.
    if user.is_superuser:
        return Role.ADMINISTRATOR
    if user.groups.filter(name=ORGANIZERS_GROUP).exists():
        return Role.ORGANIZER
    return Role.PARTICIPANT
