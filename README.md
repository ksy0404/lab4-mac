# Лабораторная работа № 4 — регистрация и мандатная модель доступа (вариант 1)

Учебное веб-приложение «Защищённое хранилище». Все документы вымышлены. Цель — регистрация с сохранением только хэша пароля и серверная проверка мандатного доступа к документам.

## 1. Запуск на Windows 10/11

Требуется Docker Desktop с Linux containers и Docker Compose V2. Откройте Docker Desktop, дождитесь запуска движка. Распакуйте архив, откройте PowerShell в папке `lab4-mac` (там, где `docker-compose.yml`).

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
docker compose up --build -d
docker compose ps
```

Скрипт создаёт `.env` из `.env.example`, генерирует случайный пароль БД и ключ подписи сессий; существующий `.env` не перезаписывает. Bypass применяется только к этому процессу PowerShell. Не публикуйте `.env`. Первый запуск требует интернета для загрузки Docker-образов и зависимостей. Дождитесь `healthy` у backend и db и состояния `Up` у frontend. Без `-d` Compose запускается в текущем терминале.

Откройте **http://localhost:8080/register**. Для проверки API: http://localhost:8080/api/health (должен вернуть `{"status":"ok"}`). Если 8080 занят, измените только `FRONTEND_PORT` в `.env`, выполните `docker compose up -d` и используйте новый порт.

```powershell
docker compose logs backend --tail 50
docker compose down
```

`down` сохраняет данные в volume. Не используйте `down -v`, если нужны зарегистрированные пользователи: эта команда удалит базу. При изменении пароля БД после инициализации volume необходимо отдельно менять пароль в PostgreSQL, поэтому не удаляйте `.env`.

## 2. Демонстрация

1. Зарегистрируйте `student_01` с учебным паролем `Study!Pass123`. Получите HTTP 201. Повторите регистрацию: HTTP 409. Для другого логина попробуйте пароль `weakpass`: HTTP 422.
2. Войдите под `student_01`. На странице ресурсов отображается `public` и четыре ресурса. Нажмите «Проверить доступ» на общедоступном документе (200), затем на секретном (403). Содержимое закрытых документов не возвращается.
3. В PowerShell назначьте уровень `internal` доверенной командой администратора:

```powershell
docker compose exec backend python -m app.manage set-clearance student_01 internal
```

Нажмите «Обновить допуск». Откройте «Внутренний регламент» (200) и «Секретный документ» (403). Чтобы сравнить двух субъектов, зарегистрируйте второго пользователя `student_02` и назначьте ему `secret` тем же способом, подставив логин и уровень. Выйдите из первого аккаунта и войдите во второй. Самостоятельная смена уровня через API не предусмотрена.

## 3. Архитектура и структура

Браузер → React + Vite + TypeScript (статические файлы в Nginx) → FastAPI → SQLAlchemy → PostgreSQL. Nginx проксирует `/api/` в backend; приложение использует единый origin. Alembic применяет миграцию перед стартом backend, создаёт таблицы и четыре демонстрационных документа. Три сервиса в Compose: frontend, backend, db. Только frontend доступен на хосте (127.0.0.1).

```text
lab4-mac/
  backend/
    app/                 # API, модели, конфигурация, безопасность, аудит, CLI
    alembic/versions/    # миграция и начальные ресурсы
    tests/               # pytest
    Dockerfile
    requirements.txt
  frontend/
    src/                 # React + TypeScript, стили
    Dockerfile
    nginx.conf.template
  db/init-test.sql       # отдельная БД для тестирования
  docs/                  # инструкции по скриншотам и дополнительному анализу
  docker-compose.yml
  .env.example
  .gitignore
  setup.ps1
  README.md
```

Таблица `users`: `id`, `login` (уникальный индекс), `password_hash`, `created_at`, `clearance` (по умолчанию public). Таблица `resources`: `id`, `title`, `classification`, `content`. Ограничения CHECK не позволяют записать произвольные метки безопасности.

## 4. Мандатная модель (MAC)

Уровни: public (0), internal (1), confidential (2), secret (3). Чтение разрешается тогда и только тогда, когда допуск пользователя ≥ секретность ресурса. Допуск определяется backend по идентификатору пользователя из подписанной сессии и актуальной записи БД, секретность — из записи ресурса. Неизвестные метки запрещаются. Ни тело, ни заголовки запроса не могут назначить допуск. Метаданные (название, метка, решение) учебных ресурсов намеренно открыты авторизованным пользователям; защищаемое содержимое возвращается только при разрешении.

| Допуск / секретность | public | internal | confidential | secret |
|---|---|---|---|---|
| public | Да | Нет | Нет | Нет |
| internal | Да | Да | Нет | Нет |
| confidential | Да | Да | Да | Нет |
| secret | Да | Да | Да | Да |

Реализовано правило чтения («no read up»). Запись и изменение документов не поддерживаются; полная модель Белла — ЛаПадулы с правилом записи не заявляется.

## 5. API

| Метод и путь | Назначение | Коды |
|---|---|---|
| GET /api/health | Проверка БД и сервера | 200 |
| POST /api/register | Регистрация: login, password | 201, 409, 422 |
| POST /api/login | Авторизация: login, password | 200, 401, 422 |
| POST /api/logout | Удаление cookie браузера | 200 |
| GET /api/me | Текущий пользователь | 200, 401 |
| GET /api/resources | Метаданные и решения о доступе | 200, 401 |
| GET /api/resources/{id} | Содержимое по MAC | 200, 401, 403, 404 |

Примеры curl (Bash/Git Bash; тестовый логин, не повторно используемый пароль):

```bash
curl -i -H 'Content-Type: application/json' -d '{"login":"api_student","password":"Api!Pass123"}' http://localhost:8080/api/register
curl -i -c cookies.txt -H 'Content-Type: application/json' -d '{"login":"api_student","password":"Api!Pass123"}' http://localhost:8080/api/login
curl -i -b cookies.txt http://localhost:8080/api/resources
curl -i -b cookies.txt http://localhost:8080/api/resources/1
curl -i -b cookies.txt http://localhost:8080/api/resources/4
curl -i -b cookies.txt -X POST http://localhost:8080/api/logout
rm cookies.txt
```

Эквивалент для Windows PowerShell (проверки 200 и 403; если пользователь уже создан в UI, пропустите регистрацию):

```powershell
$base = 'http://localhost:8080/api'
$body = @{login='api_student'; password='Api!Pass123'} | ConvertTo-Json
Invoke-RestMethod "$base/register" -Method Post -ContentType 'application/json' -Body $body
Invoke-RestMethod "$base/login" -Method Post -ContentType 'application/json' -Body $body -SessionVariable labSession
Invoke-RestMethod "$base/resources" -WebSession $labSession
Invoke-RestMethod "$base/resources/1" -WebSession $labSession
try { Invoke-RestMethod "$base/resources/4" -WebSession $labSession } catch { $_.Exception.Response.StatusCode; $_.ErrorDetails.Message }
Invoke-RestMethod "$base/logout" -Method Post -WebSession $labSession
```

Не показывайте cookie и ключи в отчёте. Примеры предназначены только для локального стенда.

## 6. Безопасность: что сделано

- Серверная валидация логина: 3–32 символа `[A-Za-z0-9._-]`; пароль: 8–128 символов, верхний и нижний регистр, цифра и знак пунктуации ASCII. Дополнительный максимум ограничивает затраты ресурсов.
- Argon2id со случайной солью из библиотеки argon2-cffi; соль и параметры содержатся в кодированной строке хэша. Настройки: `ARGON2_TIME_COST=3`, `ARGON2_MEMORY_COST=65536` КиБ, `ARGON2_PARALLELISM=4`. При входе возможен rehash при изменении параметров. Пароли не сохраняются в открытом виде; ошибочные ответы не включают исходный ввод.
- Уникальность логина обеспечивается БД и обработкой конкурентной ошибки IntegrityError; ORM использует параметризованные выражения.
- JWT HS256 с проверкой подписи, срока, issuer и audience, сессия 30 минут. Cookie HttpOnly, SameSite=Strict, путь `/api`. Допуск считывается из БД на каждом запросе. Logout удаляет cookie, но не отзывает ранее скопированный JWT до истечения срока.
- Структурированные JSON-логи INFO/ERROR без тел запросов, сырых паролей и токенов. У логов отключён вывод SQL-параметров и HTTP access log.
- Непубличные сервисы, ограничения размера HTTP-запроса, CSP, защита от встраивания и MIME-sniffing, `Cache-Control: no-store` для API.
- `.env` исключён из Git; реальные секреты генерируются локально.

Ограничения учебного стенда: локальный HTTP, `SESSION_SECURE=false`; для реального развёртывания потребуются HTTPS и Secure cookie, отзыв сессий, ограничение частоты запросов, отдельные непривилегированные роли БД и полноценный аудит. Не используйте реальные конфиденциальные данные. Полный пентест и эксплуатационная аттестация не проводились.

## 7. Проверка БД, миграций, логов и тестов

```powershell
docker compose exec db psql -U lab4 -d lab4 -c "SELECT id, login, password_hash, clearance, created_at FROM users ORDER BY id;"
docker compose exec db psql -U lab4 -d lab4 -c "SELECT id, title, classification FROM resources ORDER BY id;"
docker compose exec backend alembic current
docker compose logs backend --tail 50
docker compose exec backend pytest -v
```

Pytest использует отдельную PostgreSQL БД `lab4_test`, созданную init-скриптом при первом запуске. Пользователи тестовой БД очищаются перед тестами; рабочая БД `lab4` не затрагивается. Без `TEST_DATABASE_URL` тесты используют временную SQLite. Если тестовая БД не была создана из-за ранее существовавшего volume, создайте её отдельно: `docker compose exec db psql -U lab4 -d lab4 -c "CREATE DATABASE lab4_test;"`. Запускать тесты параллельно не следует.

12 тестов: регистрация и хэш, повторный логин, слабый пароль, неправильный логин, разрешённый и запрещённый MAC-доступ, отсутствие сессии, запрет самоповышения, cookie и logout, поддельная сессия, безопасные логи, матрица MAC.

## 8. Git, скриншоты и сдача

См. `docs/DEMO.md`. Создайте реальный репозиторий команды, добавьте только фактически выполненные участниками изменения и зафиксируйте их коммитами. В README допишите имена и фактический вклад каждого участника. Не добавляйте `.env`, cookies.txt, реальные пароли или скриншоты с токенами. Отчёт по ГОСТ формируется отдельно по результатам реального запуска.

Дополнительные материалы преподавателя: SAST, SonarQube, DAST, Nuclei. В `docs/SECURITY_REVIEW.md` предложен необязательный этап проверки. Его результаты пока не заявлены.
