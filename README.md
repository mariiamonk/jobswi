#  Job Aggregator

Jobswi — это агрегатор вакансий с интеграцией HeadHunter (HH) API, предназначенный для автоматического сбора, структурирования и подбора актуальных предложений о работе на основе профиля и навыков пользователя.

## Технологический стек

* **Backend:** Python 3.14, FastAPI
* **Database:** PostgreSQL 16 (via Docker)
* **ORM & DB Tools:** SQLAlchemy 2.0, Psycopg2 / Psycopg3
* **Authentication:** JWT, Passlib (Bcrypt)
* **API Integration:** HeadHunter REST API (`api.hh.ru`)
* **Environment & Management:** Docker, Docker Compose, `uvicorn`, `python-dotenv`

---

## Структура проекта

```text
jobswi-backend/
├── app/
│   ├── api/                  # обработка запросов
│   │   ├── v1/
│   │   │   ├── auth.py       # Аутентификация, регистрация, JWT
│   │   │   └── vacancies.py  # Эндпоинты сбора и поиска вакансий
│   ├── core/                 # настройки 
│   │   ├── config.py         # Переменные окружения
│   │   └── security.py       # Хеширование паролей и генерация токенов
│   ├── db/                   # База данных
│   │   ├── session.py        # Подключение к PostgreSQL и сессии
│   │   └── models.py         # SQLAlchemy ORM модели
│   └── services/             # Сервисный слой и бизнес-логика
│       └── hh_service.py     # Взаимодействие с HH API и обработка данных
├── .env                      # Конфигурация окружения (пароли, ключи)
├── docker-compose.yml        # Инфраструктура PostgreSQL
├── Dockerfile                # Сборка контейнера приложения
├── main.py                   # Точка входа в FastAPI приложение
└── requirements.txt          # Зависимости
```

```
main.py -- запуск приложения
Создаёт приложение FastAPI и подключает к нему API-маршруты.

app/api/ -- обработка запросов
Файлы auth.py, profiles.py, search_preferences.py, vacancies.py описывают, какие запросы принимает сервер и что на них отвечает.

app/core/ -- настройки и безопасность
config.py загружает настройки, security.py содержит функции, связанные с защитой данных и авторизацией.

app/db/ -- работа с базой данных
models.py описывает таблицы, session.py отвечает за подключение и сессии SQLAlchemy.

app/schemas/ -- формат данных
Pydantic-схемы определяют, какие данные принимает API и какие данные может возвращать.

app/services/ -- выполнение задач
hh_service.py работает с API HeadHunter, а vacancy_service.py сохраняет и обновляет вакансии.

tests/ — автоматические проверки
Проверяет авторизацию, профили, предпочтения, работу с HeadHunter и вакансиями.
```
---

## Быстрый запуск

```bash.sh
cd jobswi-backend

python -m venv .vev
source .vev/bin/activate

pip install -r requirements.txt

docker compose up -d
```
Создайте файл .env в корневой папке проекта со следующим содержимым:
```
DATABASE_URL=postgresql+psycopg2://jobswi_user:jobswi_password@127.0.0.1:5432/jobswi_db
SECRET_KEY=your_super_secret_jwt_key_here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
HH_USER_AGENT=JobswiApp/1.0
```
Приложение будет доступно по адресу: http://127.0.0.1:8000:
```
uvicorn main:app --reload
```

## Roadmap
### Этап 1
- [x] Реализовать регистрацию и авторизацию пользователей. refresh, проверка почты
- [x] Подключить HeadHunter API, получать и сохранять вакансии в базе данных. 
- [x] Реализовать основные запросы для работы с пользователями и вакансиями.

### Этап 2
- [ ] Реализовать поиск и фильтрацию вакансий, подбор вакансий под пользователя, добавление вакансий в избранное.

### Этап 3
- [ ] Разработать frontend и связать его с backend. Добавить оставшуюся функциональность.