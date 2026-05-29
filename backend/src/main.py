import os
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import socketio
from tortoise.contrib.fastapi import register_tortoise

# Импортируем роутеры API (подставь свои пути)
from src.api.v1 import tickets 
from src.api.v1 import auth
from src.api.v1 import departments
from src.transport.socket_handler import SocketHandler

# Импортируем зависимости из нашего файла
from src.dependencies import (
    get_confluence_source,
    sio, 
    get_auth_service, get_socket_emitter, 
    get_ticket_repository, get_operator_repository, 
    get_chat_repository, get_department_repository,
    get_access_control_service, get_ticket_service, 
    get_escalation_service, get_generation_service, 
    get_chat_core,
    get_vector_db, get_embedding_service,
    get_knowledge_ingestion_service, get_knowledge_retrieval_service, get_processor_registry
)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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
app.include_router(departments.router)


# Событие старта для инициализации сервисов управления знаниями
@app.on_event("startup")
async def startup_event():
        """Инициализация векторной БД и сервисов управления знаниями при старте приложения."""
        try:
                logger.info("Инициализация сервисов управления знаниями...")

                # Инициализировать Qdrant
                vector_db = get_vector_db()
                await vector_db.create_collection()
                logger.info("Векторная база данных успешно инициализирована")

                # Инициализировать сервис эмбеддингов
                embedding_service = get_embedding_service()
                logger.info(f"Сервис эмбеддингов инициализирован, модель: {embedding_service.model}")

                # Отметить готовность сервисов управления знаниями
                ingestion_service = get_knowledge_ingestion_service(get_processor_registry(), embedding_service, vector_db)
                confluence_source = get_confluence_source()

                await vector_db.delete_by_type("confluence")
                docs = await confluence_source.fetch()
                for doc in docs:
                    await ingestion_service.ingest(doc)

                retrieval_service = get_knowledge_retrieval_service(embedding_service, vector_db)
                logger.info("Сервисы инжеста и поиска знаний готовы")

        except Exception as e:
                logger.error(f"Ошибка при инициализации сервисов управления знаниями: {e}", exc_info=True)
                raise

# 3. Ручная сборка зависимостей для Socket.IO (т.к. Depends() здесь не работает)
ticket_repo = get_ticket_repository()
operator_repo = get_operator_repository()
chat_repo = get_chat_repository()
dept_repo = get_department_repository()

auth_service = get_auth_service()
socket_emitter = get_socket_emitter()

access_control = get_access_control_service(ticket_repo, operator_repo)

# Получить сервисы знаний для инъекции
embedding_service = get_embedding_service()
vector_db = get_vector_db()
# Создать сервисы знаний вручную (без FastAPI Depends)
from src.services.knowledge.ingestion import KnowledgeIngestionService
from src.services.knowledge.retrieval import KnowledgeRetrieverService
from src.services.ai_analysis.classification import TicketClassificationService
from src.services.ai_analysis.extraction import SolutionExtractorService
from src.services.ai_analysis.summary import TicketSummaryService
from src.services.knowledge.process.confluence_processor import ConfluenceKnowledgeDocumentProcessor
from src.services.knowledge.process.ticket_processor import TicketKnowledgeDocumentProcessor
from src.services.knowledge.process.generic_processor import GenericKnowledgeDocumentProcessor

# Зарегистрировать процессоры
registry = get_processor_registry()
registry.register("confluence", ConfluenceKnowledgeDocumentProcessor())
registry.register("ticket", TicketKnowledgeDocumentProcessor())
registry.register("generic", GenericKnowledgeDocumentProcessor())

ingestion_service = KnowledgeIngestionService(registry, embedding_service, vector_db)
retrieval_service = KnowledgeRetrieverService(vector_db)

classification_service = TicketClassificationService("")
extraction_service = SolutionExtractorService()
summary_service = TicketSummaryService("")

# Построить сервисы с корректными зависимостями
ticket_service = get_ticket_service(ticket_repo, chat_repo, socket_emitter, ingestion_service, extraction_service)
escalation_service = get_escalation_service(ticket_repo, chat_repo, dept_repo, socket_emitter, classification_service, summary_service)
generation_service = get_generation_service(retrieval_service)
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