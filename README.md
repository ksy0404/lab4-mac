[README.md](https://github.com/user-attachments/files/36264632/README.md)
# Лабораторная работа № 4. Вариант 1 — MAC

Веб-приложение для регистрации пользователей и мандатного разграничения доступа к документам.

## Запуск

Требуется Docker с Docker Compose. В корневой папке проекта на Windows выполните:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
docker compose up --build -d
```

Скрипт создаёт `.env` на основе `.env.example` и генерирует секретные значения. На Linux можно скопировать `.env.example` в `.env` и заменить все значения `REPLACE_WITH_*` собственными случайными секретами (одинаковый пароль БД в `POSTGRES_PASSWORD`, `DATABASE_URL` и `TEST_DATABASE_URL`), затем выполнить `docker compose up --build -d`.

Страница регистрации: http://localhost:8080/register

Миграции Alembic применяются автоматически при запуске backend.

## Структура проекта

```text
backend/
  app/                 # API, модели, проверка доступа, логирование
  alembic/             # миграции PostgreSQL
  tests/               # автоматические тесты
  Dockerfile
frontend/
  src/                 # React, TypeScript, CSS
  Dockerfile
  nginx.conf.template
db/                   # инициализация тестовой БД
docker-compose.yml    # frontend, backend, db
.env.example         # пример конфигурации
setup.ps1            # создание .env на Windows
```

Стек: React, Vite, TypeScript, FastAPI, SQLAlchemy, PostgreSQL, Alembic, Docker Compose.

## Мандатная модель доступа

| Уровень | Значение |
| --- | ---: |
| public — общедоступный | 0 |
| internal — внутренний | 1 |
| confidential — конфиденциальный | 2 |
| secret — секретный | 3 |

Чтение разрешено, если уровень допуска пользователя не ниже уровня секретности ресурса. Проверка выполняется на backend по данным PostgreSQL. При недостаточном допуске сервер возвращает HTTP 403 без содержимого документа.

Новые пользователи получают `public`. Изменение допуска выполняется администратором:

```bash
docker compose exec backend python -m app.manage set-clearance api_student internal
```

## API

| Метод | Путь | Назначение |
| --- | --- | --- |
| GET | `/api/health` | Проверка состояния приложения |
| POST | `/api/register` | Регистрация (201, 409, 422) |
| POST | `/api/login` | Авторизация |
| POST | `/api/logout` | Выход |
| GET | `/api/me` | Данные текущего пользователя |
| GET | `/api/resources` | Список ресурсов и результат проверки доступа |
| GET | `/api/resources/{id}` | Чтение документа (200, 403 при недостаточном допуске) |

### Примеры curl (Bash / Git Bash)

```bash
BASE=http://localhost:8080/api
curl -i -H 'Content-Type: application/json' -d '{"login":"api_student","password":"Api!Pass123"}' "$BASE/register"
curl -i -c cookies.txt -H 'Content-Type: application/json' -d '{"login":"api_student","password":"Api!Pass123"}' "$BASE/login"
curl -i -b cookies.txt "$BASE/resources"
curl -i -b cookies.txt "$BASE/resources/1"
curl -i -b cookies.txt "$BASE/resources/4"
curl -i -b cookies.txt -X POST "$BASE/logout"
rm cookies.txt
```

Для нового пользователя с допуском `public` запрос ресурса 1 возвращает HTTP 200, ресурса 4 — HTTP 403. Приведённый пароль предназначен только для тестирования.

## Безопасность: что сделано

- Пароли хэшируются алгоритмом Argon2id со случайной солью. Параметры хэширования задаются в `.env`.
- Логин и пароль валидируются на сервере; уникальность логина обеспечивается ограничением БД.
- Авторизация использует подписанную сессию в HttpOnly-cookie; уровень допуска определяется на сервере.
- Структурированные логи INFO и ERROR не содержат открытых паролей.
- `.env` исключён из Git. Для публикации через HTTPS необходимо настроить `SESSION_SECURE=true`.

## Тестирование

```bash
docker compose exec backend pytest -v
docker compose logs backend --tail 50
```

Тесты проверяют регистрацию, дублирование логина, валидацию и разрешённый/запрещённый доступ. При штатном запуске Compose используется отдельная тестовая БД `lab4_test`.
