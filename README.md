# Kittygram: контейнеры и CI/CD

Kittygram — приложение для публикации фотографий котиков. Пользователь может
зарегистрироваться, войти, создать и отредактировать карточку котика,
загрузить фотографию и указать достижения.

Стек: Python 3.12, Django 5.1, Django REST Framework, Djoser, Gunicorn,
PostgreSQL 13, React, Nginx, Docker Compose, GitHub Actions.

## Архитектура

Адрес приложения: http://localhost:8001/.
Gateway передаёт `/api/` и `/admin/` бэкенду, а frontend, статику и изображения
отдаёт из общих томов. Backend обращается к db по внутренней сети Compose.
Порт PostgreSQL на компьютер не публикуется.

Тома: `pg_data` — база данных, `static` — сборка frontend и статика backend,
`media` — загруженные изображения. Сборка React копируется в корень тома
static; collectstatic сохраняет статику Django в подкаталог static того же тома.

## Окружение

Нужны Docker Engine и Docker Compose v2. На Windows подходит Docker Desktop
с Linux containers. Скопируйте пример и заполните собственными значениями:

```powershell
Copy-Item .env.example .env
```

Файл `.env` исключён из Git.

| Переменная | Назначение |
| --- | --- |
| POSTGRES_DB | Имя базы |
| POSTGRES_USER | Пользователь базы |
| POSTGRES_PASSWORD | Собственный пароль базы |
| DB_HOST | Имя сервиса: db |
| DB_PORT | Порт: 5432 |
| SECRET_KEY | Собственный случайный секрет Django |
| ALLOWED_HOSTS | localhost,127.0.0.1 |
| DEBUG | False для готовых образов |
| TIME_ZONE | Europe/Moscow |
| DOCKERHUB_USERNAME | Логин владельца образов |
| IMAGE_TAG | latest или SHA коммита |

Для отдельных Python-проверок без PostgreSQL доступна переменная
`USE_SQLITE=True`. В контейнерах используйте PostgreSQL.

## Локальная сборка

```powershell
docker compose up -d --build
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py collectstatic --noinput
docker compose ps -a
```

При необходимости создайте администратора:

```powershell
docker compose exec backend python manage.py createsuperuser
```

## GitHub Actions и Docker Hub

В GitHub откройте Settings → Secrets and variables → Actions.
Создайте repository secrets:

- DOCKERHUB_USERNAME — логин Docker Hub;
- DOCKERHUB_TOKEN — токен Docker Hub с правом записи образов.

Workflow `.github/workflows/main.yml` проверяет backend через ruff,
запускает тесты backend с PostgreSQL, тесты и сборку frontend.
Проверки выполняются при push в любую ветку и при pull request.
После успешных проверок push в main или master публикует три образа:
`<логин>/kittygram_backend`, `<логин>/kittygram_frontend`,
`<логин>/kittygram_gateway`. Теги: latest и SHA коммита.
Копия workflow для проверки задания — `kittygram_workflow.yml`.
После изменения workflow обновляйте обе копии.

## Запуск опубликованных образов и обновление

Дождитесь успешного workflow. Укажите свой логин Docker Hub в `.env`.

```powershell
docker compose stop
docker compose -f docker-compose.production.yml pull
docker compose -f docker-compose.production.yml up -d
docker compose -f docker-compose.production.yml exec backend python manage.py migrate
docker compose -f docker-compose.production.yml exec backend python manage.py collectstatic --noinput
docker compose -f docker-compose.production.yml ps -a
```

Откройте http://localhost:8001/. Контейнер frontend одноразовый:
после копирования файлов нормален статус Exited (0).

## Проверка работы

Проверьте регистрацию, вход, создание и редактирование котика, загрузку
и отображение изображения. Откройте `/api/cats/` и `/admin/`: стили должны
загружаться. Заголовок Server должен содержать nginx без номера версии.

```powershell
docker compose -f docker-compose.production.yml restart
docker compose -f docker-compose.production.yml ps -a
```

После перезапуска котик и изображение должны сохраниться. Не удаляйте тома.

## Результаты при подготовке

- ruff: код backend проходит проверку.
- Миграции: незаписанных изменений моделей нет.
- Django: 3 теста прошли локально с SQLite — список котиков,
  регистрация и токен, создание и изменение котика с изображением.
- React: тест страницы входа и production-сборка в режиме CI прошли.
- Проверка контейнеров, публикация в Docker Hub и ручная проверка
  сохранности данных требуют работающего Docker и настроенных secrets;
  на момент подготовки они ещё не выполнены.

Корневые тесты исходного репозитория рассчитаны на прежнее задание
с публичными доменами Kittygram и Taski. Предоставленное актуальное задание
требует локального запуска на порте 8001. Параметры публичного сервера
для старых тестов не создавались.
