from django.db import models
from django.conf import settings


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    patronymic = models.CharField('Отчество', max_length=100, blank=True)
    organization = models.CharField('Организация или вуз', max_length=200, blank=True)
    faculty = models.CharField('Факультет', max_length=150, blank=True)
    study_group = models.CharField('Учебная группа', max_length=50, blank=True)
    phone = models.CharField('Телефон', max_length=30, blank=True)


class Feedback(models.Model):
    name = models.CharField('Имя', max_length=120)
    email = models.EmailField('Электронная почта')
    subject = models.CharField('Тема', max_length=150)
    text = models.TextField('Сообщение', max_length=3000)
    created_at = models.DateTimeField('Получено', auto_now_add=True)
    is_read = models.BooleanField('Рассмотрено', default=False)

    class Meta:
        ordering = ['-created_at', '-pk']
        verbose_name = 'обращение'
        verbose_name_plural = 'обращения'

    def __str__(self):
        return self.subject
