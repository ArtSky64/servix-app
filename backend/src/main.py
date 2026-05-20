import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import socketio
from tortoise.contrib.fastapi import register_tortoise

# Импортируем роутеры API (подставь свои пути)
from src.api.v1 import tickets 
from src.api.v1 import auth
from src.transport.socket_handler import SocketHandler

# Импортируем зависимости из нашего файла
from src.dependencies import (
    sio, 
    get_auth_service, get_socket_emitter, 
    get_ticket_repository, get_operator_repository, 
    get_chat_repository, get_department_repository,
    get_access_control_service, get_ticket_service, 
    get_escalation_service, get_generation_service, 
    get_chat_core
)

# 1. Создаем FastAPI приложение
app = FastAPI(title="Helpdesk AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2. Подключаем HTTP роутеры
app.include_router(tickets.router)
app.include_router(auth.router)


# 3. Ручная сборка зависимостей для Socket.IO (т.к. Depends() здесь не работает)
ticket_repo = get_ticket_repository()
operator_repo = get_operator_repository()
chat_repo = get_chat_repository()
dept_repo = get_department_repository()

auth_service = get_auth_service()
socket_emitter = get_socket_emitter()

access_control = get_access_control_service(ticket_repo, operator_repo)
ticket_service = get_ticket_service(ticket_repo, chat_repo, socket_emitter)
escalation_service = get_escalation_service(ticket_repo, chat_repo, dept_repo, socket_emitter)
generation_service = get_generation_service()

chat_core = get_chat_core(
    chat_instance_repository=chat_repo,
    ticket_repository=ticket_repo,
    socket_emitter=socket_emitter,
    ticket_service=ticket_service,
    escalation_service=escalation_service,
    generation_service=generation_service
)


# 4. Инициализация и регистрация обработчика сокетов
socket_handler = SocketHandler(
    namespace="",
    chat_core=chat_core,
    ticket_service=ticket_service,
    socket_emitter=socket_emitter,
    auth_service=auth_service,
    access_control=access_control
)
sio.register_namespace(socket_handler)


# 5. Оборачиваем FastAPI приложение в ASGI-приложение Socket.IO
# Именно sio_app будет принимать все входящие подключения и распределять их
sio_app = socketio.ASGIApp(socketio_server=sio, other_asgi_app=app)

DB_URL = os.getenv("DATABASE_URL", "sqlite://db.sqlite3")

# 6. Инициализация базы данных Tortoise ORM
register_tortoise(
    app,
    db_url=DB_URL, # Или твоя строка подключения к PostgreSQL (asyncpg://...)
    modules={"models": ["src.database.models"]}, # Укажи правильный путь к файлу с моделями
    generate_schemas=True, # Оставь True для автосоздания таблиц при старте (удобно для тестов)
    add_exception_handlers=True,
)