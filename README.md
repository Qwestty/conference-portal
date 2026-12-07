# Информационная система для организации взаимодействия между организаторами и участниками научной конференции

Портал научной конференции на Python и Django. Участники подают доклады и общаются с организаторами в личном кабинете. Организаторы рассматривают заявки, публикуют программу и формируют отчёты. Администратор управляет конференциями, пользователями и обращениями.

## Первый запуск

Выполни команды в PowerShell из папки `conference-portal`.

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
```

## Запуск локального сервера

```powershell
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Открой [портал конференции](http://127.0.0.1:8000/). Чтобы остановить сервер, запущенный в этом окне, нажми `Ctrl+C` в PowerShell.

## Обновление рабочей копии

После получения новой версии из Git останови сервер и выполни команды из папки проекта.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Миграции дополняют структуру текущей базы SQLite. Существующие заявки и их файлы продолжают использоваться.

## Демонстрация с готовыми заявками

Для демонстрации есть база `demo/conference.sqlite3` и файлы докладов в `demo/uploads`. В ней учебные даты, три заявки с разными статусами, опубликованное выступление, переписка и обращение. В отдельном окне PowerShell из папки проекта подготовь демонстрационную папку.

```powershell
$env:PORTAL_DATA_DIR = Join-Path (Get-Location).Path 'demo-local'
$demoDatabase = Join-Path $env:PORTAL_DATA_DIR 'db.sqlite3'
$demoFiles = Join-Path $env:PORTAL_DATA_DIR 'media\submissions'
New-Item -ItemType Directory -Force $demoFiles | Out-Null
if (-not (Test-Path $demoDatabase)) {
    Copy-Item .\demo\conference.sqlite3 $demoDatabase
    Copy-Item .\demo\uploads\* $demoFiles
}
.\.venv\Scripts\python.exe manage.py migrate
```

Назначь пароли для трёх учебных учётных записей. PowerShell попросит ввести каждый пароль дважды.

```powershell
.\.venv\Scripts\python.exe manage.py changepassword demo_student
.\.venv\Scripts\python.exe manage.py changepassword demo_organizer
.\.venv\Scripts\python.exe manage.py changepassword demo_admin
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Окно PowerShell с `PORTAL_DATA_DIR` использует демобазу. В других окнах проект по умолчанию использует свою обычную `db.sqlite3`.

## Программа, общение и отчёт

1. Войди как организатор. В разделе «Управление программой» выбери принятый доклад, укажи время и аудиторию, отметь «Показать в открытой программе» и сохрани.
2. Открой «Переписку по заявке» из карточки доклада. После отправки сообщения у собеседника появится запись в разделе «Уведомления».
3. В кабинете организатора открой «Отчёты», выбери конференцию и при необходимости статус заявок. Кнопка «Скачать Excel» выгрузит таблицу с заявками.
4. Отправь сообщение со страницы «Контакты». В кабинете администратора открой «Обращения» и проверь сообщение.

В панели администратора можно создать новую конференцию, добавить секции и выбрать организаторов.

1. Войди как участник. В кабинете нажми «Подать заявку», выбери секцию, заполни название и аннотацию, приложи PDF или DOCX до 10 МБ.
2. Отправь заявку. На её странице появится статус «Подана», а в кабинете она появится в списке «Мои заявки».
3. Выйди и войди как организатор. Нажми «Заявки конференций», открой заявку и скачай файл.

## Как проверить рассмотрение

1. В карточке заявки выбери решение. При отклонении или возврате на доработку напиши причину для участника.
2. Открой карточку от имени участника. Решение и комментарий видны в истории рассмотрения.
3. Если заявка вернулась на доработку, загрузи исправленный файл. Статус снова станет «Подана», а обе версии файла будут доступны в карточке. Организатор может принять решение по новой версии.

## Как проверить роли

1. Зарегистрируйся на странице [регистрации](http://127.0.0.1:8000/register/). После регистрации откроется кабинет участника.
2. Создай администратора командой ниже. Введи имя пользователя и свой пароль. Войди с этой учётной записью через [форму входа](http://127.0.0.1:8000/login/).
3. В кабинете администратора нажми «Управлять пользователями». Открой второго зарегистрированного пользователя, добавь его в группу «Организаторы» и сохрани изменения. При входе с этой учётной записью откроется кабинет организатора.

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

## Размещение на PythonAnywhere

В бесплатном аккаунте создай Web app с настройкой Manual configuration и Python 3.13. Помести проект в каталог `conference-portal` в домашней папке. В Bash из папки проекта подготовь окружение и сохрани демонстрационную базу в отдельном каталоге.

```bash
python3.13 -m venv ~/portal-venv
~/portal-venv/bin/python -m pip install -r requirements.txt
mkdir -p ~/conference-data/media/submissions
cp -n demo/conference.sqlite3 ~/conference-data/db.sqlite3
cp -n demo/uploads/* ~/conference-data/media/submissions/
umask 077
if [ ! -f ~/conference-data/secret-key ]; then
    ~/portal-venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(48))' > ~/conference-data/secret-key
fi
export PORTAL_DATA_DIR=~/conference-data
~/portal-venv/bin/python manage.py migrate
~/portal-venv/bin/python manage.py collectstatic --noinput
```

На вкладке Web укажи путь к окружению `/home/ИМЯ/portal-venv`. Помести этот блок в файл WSGI и подставь в нём адрес своего сайта.

```python
import os
import sys
from pathlib import Path

home = Path.home()
domain = 'ИМЯ.pythonanywhere.com'
data_dir = home / 'conference-data'
sys.path.insert(0, str(home / 'conference-portal'))

os.environ.update(
    DJANGO_DEBUG='0',
    DJANGO_SECRET_KEY=(data_dir / 'secret-key').read_text(encoding='utf-8').strip(),
    DJANGO_ALLOWED_HOSTS=domain,
    DJANGO_CSRF_TRUSTED_ORIGINS=f'https://{domain}',
    PORTAL_DATA_DIR=str(data_dir),
    PORTAL_HTTPS_AT_PROXY='1',
)

from config.wsgi import application
```

На вкладке Web сопоставь URL `/static/` с папкой `/home/ИМЯ/conference-portal/staticfiles`, включи Force HTTPS и нажми Reload. Файлы докладов выдаются из личного кабинета с проверкой прав. Чтобы проверить роли в опубликованной версии, назначь отдельные пароли учебным учётным записям командой `manage.py changepassword` в консоли с `PORTAL_DATA_DIR=~/conference-data`.
