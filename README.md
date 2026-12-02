# Servix App — AI-служба поддержки

Helpdesk-платформа с AI-ассистентом первой линии. Пользователь открывает чат, бот отвечает на основе базы знаний (RAG), а при необходимости тикет эскалируется оператору нужного отдела. Оператор видит очередь, берёт тикеты в работу, меняет приоритет, переводит между отделами и закрывает обращения.

## Возможности

- Гостевой чат без регистрации: гостю выдаётся JWT.
- AI-ответы со стримингом на основе RAG (Qdrant + эмбеддинги `BAAI/bge-m3`).
- Классификация обращений, извлечение решения и краткое резюме тикета через LLM.
- Автоматическая маршрутизация и эскалация в отдел по категории обращения.
- Консоль оператора: очередь тикетов, история, взятие в работу, приоритет, заметки, перевод, закрытие.
- Оценка качества обслуживания от 1 до 5.
- Загрузка знаний из Confluence и из закрытых тикетов.
- Realtime через Socket.IO: сообщения, стриминг ответа, обновления тикета, запросы оценки и подтверждения решения.

## Стек

| Слой | Технологии |
|------|------------|
| Backend | Python 3.11, FastAPI, python-socketio, Tortoise ORM, Pydantic |
| LLM / RAG | OpenRouter (OpenAI-совместимый API), LangChain, sentence-transformers (`BAAI/bge-m3`), Qdrant |
| База данных | PostgreSQL 15 |
| Frontend | Vue 3, Vite, Vue Router, Tailwind CSS 4, socket.io-client, marked |
| Инфраструктура | Docker, Docker Compose |

## Архитектура

```mermaid
flowchart LR
    U[Пользователь / гость] -->|HTTP + Socket.IO| B[FastAPI + Socket.IO]
    O[Оператор] -->|HTTP + Socket.IO| B
    B --> DB[(PostgreSQL)]
    B --> Q[(Qdrant)]
    B --> LLM[LLM / OpenRouter]
    B --> EMB[sentence-transformers]
    B --> C[Confluence]
    B --> F[Vue frontend]
```

## Структура репозитория

```
backend/
  src/
    api/v1/                 # HTTP-роутеры: auth, tickets, departments
    database/               # модели Tortoise ORM
    repositories/           # доступ к данным
    services/               # бизнес-логика: auth, tickets, chat, escalation, access control
    services/ai_analysis/   # классификация, извлечение решения, саммари
    services/knowledge/     # RAG: эмбеддинги, Qdrant, ingestion, retrieval, Confluence
    transport/              # Socket.IO: обработчики, комнаты, события
  Dockerfile
  requirements.txt
frontend/
  helpdesk-client/          # Vue 3 SPA: /user и /operator
docker-compose.yml
```

## Быстрый старт

### 1. Переменные окружения

Создайте `.env` в корне проекта:

```env
DATABASE_URL=asyncpg://postgres:superpassword@db:5432/helpdesk
QDRANT_URL=http://qdrant:6333
EMBEDDING_MODEL=BAAI/bge-m3
LLM_MODEL=qwen/qwen3.5-9b
OPENROUTER_API_KEY=...
CONFLUENCE_URL=https://confluence.example.com
CONFLUENCE_USERNAME=...
CONFLUENCE_API_TOKEN=...
CONFLUENCE_SPACE=...
KNOWLEDGE_RETRIEVAL_TOP_K=5
JWT_SECRET_KEY=change-me
DEBUG=false
LOG_LEVEL=INFO
```

`.env` исключён из git. Не коммитьте реальные ключи и токены.

### 2. Запуск backend и инфраструктуры

```bash
docker compose up --build
```

- API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- PostgreSQL: `localhost:5432`
- Qdrant: `localhost:6333`

При старте backend создаёт коллекцию в Qdrant, загружает эмбеддинги и переиндексирует документы Confluence. Первый запуск может быть долгим из-за скачивания модели `BAAI/bge-m3`.

### 3. Запуск frontend

```bash
cd frontend/helpdesk-client
npm install
npm run dev
```

- Чат пользователя: http://localhost:5173/user
- Консоль оператора: http://localhost:5173/operator

Frontend обращается к `http://localhost:8000` через константу `API_BASE` в `UserView.vue` и `OperatorView.vue`.

## HTTP API

Базовый префикс: `/api/v1`.

### Авторизация

| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/auth/guest/login` | создать гостевого пользователя и получить JWT |
| POST | `/auth/operator/login` | вход оператора по email и паролю |

### Тикеты

Требуется заголовок `Authorization: Bearer <token>`.

| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/tickets` | создать тикет |
| GET | `/tickets` | список тикетов: оператор — по отделу, пользователь — свои |
| GET | `/tickets/{id}/history` | история сообщений |
| POST | `/tickets/{id}/claim` | взять тикет в работу (оператор) |
| POST | `/tickets/{id}/transfer` | перевести тикет в другой отдел |
| POST | `/tickets/{id}/priority` | изменить приоритет (1–5) |
| POST | `/tickets/{id}/add_note` | добавить заметку |
| POST | `/tickets/{id}/close` | закрыть тикет |

### Отделы

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/departments` | список отделов (только оператор) |

## Socket.IO

Подключение с JWT:

```js
io("http://localhost:8000", { auth: { token } });
```

События клиент → сервер: `join_ticket`, `join_department`, `send_message`, `answer_resolution`, `answer_rating`.

События сервер → клиент: `chat_message`, `stream_chunk`, `ui_action`, `ticket_update`, `server_error`.

Комнаты: `ticket:<uuid>` и `department:<uuid>`.

## Статусы тикета

```
ai_active -> routing -> pending_operator -> operator_active -> closed
```

## Разработка

Запуск backend без Docker:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn src.main:sio_app --reload
```

PostgreSQL и Qdrant можно поднять отдельно:

```bash
docker compose up db qdrant
```

## Текущие ограничения

- Для старта backend обязательны переменные `CONFLUENCE_*`: источник Confluence создаётся при импорте и без них приложение не запустится.
- `API_BASE` во frontend захардкожен на `http://localhost:8000`.
- В `OperatorView.vue` используется фиксированный `department_id`.
- Миграции не настроены: схемы таблиц создаются автоматически (`generate_schemas=True`).
