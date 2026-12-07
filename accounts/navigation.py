PORTAL_MENU = [
    ('accounts:home', 'Главная'),
    ('accounts:conferences', 'Конференции'),
    ('accounts:sections', 'Секции'),
    ('accounts:dates', 'Сроки'),
    ('accounts:participation', 'Участие'),
    ('accounts:paper-guide', 'Требования к докладу'),
    ('accounts:program', 'Программа'),
    ('accounts:materials', 'Памятка'),
    ('accounts:faq', 'Вопросы'),
    ('accounts:contacts', 'Контакты'),
]


def portal_menu(request):
    return {'portal_menu': PORTAL_MENU}
