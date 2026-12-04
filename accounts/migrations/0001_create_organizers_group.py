from django.db import migrations


def create_organizers_group(apps, schema_editor):
    group = apps.get_model('auth', 'Group')
    group.objects.using(schema_editor.connection.alias).get_or_create(
        name='Организаторы',
    )


class Migration(migrations.Migration):
    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        # При откате сохраняем группу и уже выданные права пользователей.
        migrations.RunPython(create_organizers_group, migrations.RunPython.noop),
    ]
