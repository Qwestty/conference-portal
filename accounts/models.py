from django.db import models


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
