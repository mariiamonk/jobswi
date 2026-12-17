# JobSwi

**Поиск работы в карточках.** JobSwi собирает вакансии с пяти площадок и показывает, насколько каждая подходит под выбранный поиск.

[Попробовать без регистрации](#demo) · [Интерфейс](#screens) · [Ранжирование](#ranking) · [Запуск](#start) · [Разработка](#dev)

![Главная страница JobSwi с рыжим котом на фоне закатного города](docs/screenshots/home.png)

<a id="demo"></a>

## Попробовать за пару минут

Для знакомства с интерфейсом достаточно **Node.js 22.12+ и npm**. В деморежиме есть четыре примера вакансий. Решения хранятся в текущей вкладке браузера. Регистрация, PostgreSQL и ключи площадок отключены.

```bash
git clone https://github.com/mariiamonk/jobswi.git
cd jobswi/frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Откройте [демоленту](http://127.0.0.1:5173/search?preview=1). 

<a id="screens"></a>

## О веб-приложении

### Отдельный профиль для каждой цели

![В профиле пользователя сохранены два поиска. Один активен, второй приостановлен](docs/screenshots/profile.png)

### Одна вакансия на экране

![Карточка аналитика данных с процентом совпадения, фильтрами и кнопками сохранения и пропуска](docs/screenshots/feed.png)

### Избранное и история откликов

![Три сохранённые вакансии на разных этапах общения с работодателями](docs/screenshots/favorites.png)

### На телефоне

<p align="center">
  <img src="docs/screenshots/mobile-profile.png" width="31%" alt="Профиль на телефоне">
  <img src="docs/screenshots/mobile-feed.png" width="31%" alt="Карточка вакансии на телефоне">
  <img src="docs/screenshots/mobile-favorites.png" width="31%" alt="Статусы откликов на телефоне">
</p>

<details>
<summary><strong>Вход и управление аккаунтом</strong></summary>

При регистрации пользователь подтверждает почту по ссылке из письма. Через почту можно восстановить доступ к аккаунту. Для хранения паролей используется Argon2id.

![Форма входа в JobSwi](docs/screenshots/login.png)

</details>

<details>
<summary><strong>Администрирование и статистика поиска</strong></summary>

Администратор управляет пользователями и видимостью вакансий. Для каждого источника доступны время ответа, ошибки, число показов, открытий и переходов к объявлению.

![Раздел управления с общей статистикой и показателями источников](docs/screenshots/admin.png)

</details>


<a id="ranking"></a>

## Как вакансии попадают в ленту

1. **Запрос.** JobSwi нормализует названия должностей, добавляет варианты написания и синонимы. 
2. **Сбор.** Адаптеры приводят ответы площадок к общему формату. 
3. **Отбор.** Сервис убирает дубликаты, скрытые вакансии и карточки, по которым пользователь уже принял решение.
4. **Оценка.** Учитываются должность, навыки, опыт, зарплата, занятость, график, формат работы и приоритеты пользователя. Если известны координаты, расстояние до выбранных станций рассчитывается по формуле гаверсинусов. 
5. **Сортировка.** При подключённой мультиязычной MiniLM сервис сравнивает описание желаемой работы с названием и текстом вакансии.

| Площадка | Получение данных | Что настроить |
| --- | --- | --- |
| hh.ru | API, включая справочники городов и метро | `HH_CLIENT_ID`, `HH_CLIENT_SECRET`, `HH_USER_AGENT` |
| Работа России | Открытый API | `TRUDVSEM_ENABLED=true` |
| SuperJob | API | `SUPERJOB_KEY` |
| Хабр Карьера | RSS по запросу | `HABR_ENABLED=true` |
| GeekJob | Поиск по заголовкам последних объявлений в публичном каталоге | `GEEKJOB_ENABLED=true` |

<a id="start"></a>

## Полный запуск через Docker Compose

Понадобятся Git, Docker с Compose v2 и SMTP-сервер для писем подтверждения. Для реального поиска подготовьте ключи подключаемых площадок. 

### 1. Подготовьте проект

```bash
git clone https://github.com/mariiamonk/jobswi.git
cd jobswi
cp -n .env.example .env
```

### 2. Заполните .env

Начните с [шаблона переменных](.env.example). Отредактируйте существующие строки и добавьте недостающие.

| Переменные | Значения для локального запуска |
| --- | --- |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Имя базы, пользователь и пароль. Compose формирует `DATABASE_URL` внутри контейнера. Для пароля удобно использовать случайную строку в формате hex |
| `SECRET_KEY`, `PASSWORD_PEPPER` | Две разные случайные строки. Сохраните их между перезапусками |
| `APP_BASE_URL`, `FRONTEND_BASE_URL` | Для обеих переменных укажите `http://127.0.0.1:8080` |
| `REFRESH_TOKEN_COOKIE_SECURE` | `false` для локального HTTP |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM_EMAIL`, `SMTP_STARTTLS` | Хост, порт, адрес отправителя и режим STARTTLS почтового сервера |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | Заполните оба поля, если сервер требует авторизацию. Для локального почтового перехватчика без авторизации оставьте оба пустыми |
| `HH_CLIENT_ID`, `HH_CLIENT_SECRET` | Обязательные поля настроек приложения. Для получения токена нужны действующие данные приложения hh.ru |
| `HH_USER_AGENT` | Название приложения и контакт разработчика, например `JobSwi/1.0 (dev@example.org)` |

Для каждого секрета можно отдельно выполнить `openssl rand -hex 32`.

### 3. Соберите приложение и примените миграции

```bash
docker compose config --quiet
docker compose build backend frontend
docker compose up -d --wait db
docker compose run --rm --no-deps backend alembic upgrade head
docker compose up -d backend frontend
docker compose ps
```

### 4. Проверьте подключение

```bash
curl -fsS http://127.0.0.1:8080/api/v1/auth/health
docker compose exec backend alembic current
docker compose exec backend python -m app.scripts.check_sources
```

<details>
<summary><strong>Как открыть раздел управления</strong></summary>

Создайте и подтвердите обычный аккаунт. Укажите его почту вместо примера и после выполнения команды войдите заново.

```bash
docker compose exec backend python -m app.scripts.create_superadmin admin@example.org
```

В приложении может быть только один главный администратор.

</details>

<a id="dev"></a>

## Разработка и MiniLM

Стандартный Dockerfile запускает поиск по правилам без весов MiniLM. Для разработки с моделью можно запустить API на компьютере через Uvicorn. 

<details>
<summary><strong>Настройка Python, PostgreSQL, модели и Vite</strong></summary>

Если основной стек уже работает, сначала остановите его командой `docker compose down`. В базовой конфигурации Compose порт PostgreSQL доступен только внутри сети Docker. Для отдельной локальной базы на порту 5433 выполните команду из корня проекта в Bash. В этом примере переменные POSTGRES_DB, POSTGRES_USER и POSTGRES_PASSWORD в файле записаны без кавычек, пробелов и комментариев в конце строки.

```bash
docker run -d --name jobswi-dev-db --env-file <(grep -E '^POSTGRES_(DB|USER|PASSWORD)=' .env) \
  -p 127.0.0.1:5433:5432 -v jobswi_dev_data:/var/lib/postgresql/data postgres:16
```

Эта команда создаёт контейнер один раз. В дальнейшем его можно запускать командой `docker start jobswi-dev-db`. Для этого способа в `.env` укажите адрес базы, подставив свои значения вместо `USER`, `PASSWORD` и `DB`. Измените также адреса для ссылок в письмах.

```dotenv
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@127.0.0.1:5433/DB
APP_BASE_URL=http://127.0.0.1:8000
FRONTEND_BASE_URL=http://127.0.0.1:5173
```

**Первый терминал** — из корня репозитория.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m alembic upgrade head
```

Для семантического поиска на Linux с CPU установите дополнительные зависимости в том же окружении. Для обычного поиска этот шаг можно пропустить.

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.8.0+cpu'
python -m pip install 'sentence-transformers==5.2.0' 'transformers==4.57.3'
python -m app.scripts.setup_semantic
```

Скрипт загружает `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` в `~/.cache/jobswi/minilm-v1` и сравнивает пары вакансий. Во время поиска модель работает локально. Путь и число потоков можно задать переменными окружения `JOBSWI_MODEL_PATH` и `JOBSWI_THREADS` до запуска процесса.

```bash
python -m uvicorn main:app --reload
```

**Второй терминал** — из корня репозитория.

```bash
cd frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

[Интерфейс](http://127.0.0.1:5173) · [Swagger UI](http://127.0.0.1:8000/docs) · [ReDoc](http://127.0.0.1:8000/redoc)

</details>

### Проверки

```bash
# В корне проекта с активным виртуальным окружением и заполненным .env
python -m pytest -q
python -m app.scripts.check_sources

# В каталоге frontend после npm ci
cd frontend
npm run lint
npm run build
```

## Где искать реализацию

| Компонент | Код |
| --- | --- |
| Интерфейс на React и TypeScript | [Страницы](frontend/src/pages) · [Модули интерфейса](frontend/src/features) · [Стили](frontend/src/styles) |
| HTTP API на FastAPI | [Точка входа](main.py) · [Маршруты](app/api/v1) |
| Сбор и фильтрация вакансий | [Лента](app/services/feed_service.py) · [Источники](app/services/providers.py) · [IT-площадки](app/services/it_sources.py) |
| Персонализация | [Правила](app/services/ranking.py) · [Навыки](app/services/evidence.py) · [Геоданные](app/services/geo.py) · [MiniLM](app/services/semantic.py) |
| PostgreSQL и SQLAlchemy | [Модели](app/db/models.py) · [Миграции Alembic](migrations/versions) |
| Тесты | [pytest](tests) |
