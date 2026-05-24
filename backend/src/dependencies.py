from uuid import UUID
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import socketio
import logging

from src.services.ticket import TicketService
from src.services.chat_core import ChatCore
from src.services.escalation import EscalationService
from src.services.generation import GenerationService
from src.services.access_control import AccessControlService
from src.services.auth import AuthService

# Сервисы управления знаниями
from src.services.knowledge.embeddings import EmbeddingService
from src.services.knowledge.vector_db import QdrantVectorDB
from src.services.knowledge.ingestion import KnowledgeIngestionService
from src.services.knowledge.retrieval import KnowledgeRetrieverService
from src.services.knowledge.process.registry import get_registry
from src.services.knowledge.process.confluence_processor import ConfluenceKnowledgeDocumentProcessor
from src.services.knowledge.process.ticket_processor import TicketKnowledgeDocumentProcessor
from src.services.knowledge.process.generic_processor import GenericKnowledgeDocumentProcessor

# AI Analysis Services
from src.services.ai_analysis.classification import TicketClassificationService
from src.services.ai_analysis.extraction import SolutionExtractorService
from src.services.ai_analysis.summary import TicketSummaryService

from src.repositories import UserRepository, OperatorRepository, TicketRepository, ChatInstanceRepository, DepartmentRepository
from src.transport.socket_emitter import SocketEmitter


logger = logging.getLogger(__name__)


# TODO Разделить на отдельные файлы


_auth_service = AuthService(secret_key="SUPER_SECRET_KEY")

sio = socketio.AsyncServer(async_mode='asgi', cors_allowed_origins='*', logger=True)

_socket_emitter = SocketEmitter(sio=sio)

security = HTTPBearer()


def get_auth_service() -> AuthService:
    return _auth_service

def get_socket_emitter() -> SocketEmitter:
    return _socket_emitter


def get_user_repository() -> UserRepository:
    return UserRepository()

def get_operator_repository() -> OperatorRepository:
    return OperatorRepository()

def get_ticket_repository() -> TicketRepository:
    return TicketRepository()

def get_chat_repository() -> ChatInstanceRepository:
    return ChatInstanceRepository()

def get_department_repository() -> DepartmentRepository:
    return DepartmentRepository()


# Сервисы управления знаниями

def get_embedding_service() -> EmbeddingService:
    """Получить сервис эмбеддингов. Инициализируется один раз и переиспользуется."""
    if not hasattr(get_embedding_service, '_instance'):
        logger.info("Инициализация EmbeddingService")
        get_embedding_service._instance = EmbeddingService()
    return get_embedding_service._instance

def get_vector_db() -> QdrantVectorDB:
    """Получить клиент векторной базы данных. Инициализируется один раз и переиспользуется."""
    if not hasattr(get_vector_db, '_instance'):
        logger.info("Инициализация QdrantVectorDB")
        get_vector_db._instance = QdrantVectorDB()
    return get_vector_db._instance

def get_knowledge_ingestion_service(
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_db: QdrantVectorDB = Depends(get_vector_db)
) -> KnowledgeIngestionService:
    """Получить сервис инжеста знаний."""
    # Зарегистрировать процессоры
    registry = get_registry()
    if not registry.is_registered("confluence"):
        registry.register("confluence", ConfluenceKnowledgeDocumentProcessor)
    if not registry.is_registered("ticket"):
        registry.register("ticket", TicketKnowledgeDocumentProcessor)
    if not registry.is_registered("generic"):
        registry.register("generic", GenericKnowledgeDocumentProcessor)
    
    return KnowledgeIngestionService(
        embedding_service=embedding_service,
        vector_db=vector_db
    )

def get_knowledge_retrieval_service(
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_db: QdrantVectorDB = Depends(get_vector_db)
) -> KnowledgeRetrieverService:
    """Получить сервис поиска/извлечения знаний."""
    return KnowledgeRetrieverService(
        embedding_service=embedding_service,
        vector_db=vector_db
    )


# AI Analysis Services

def get_classification_service() -> TicketClassificationService:
    """Получить сервис классификации тикетов."""
    return TicketClassificationService()

def get_extraction_service() -> SolutionExtractorService:
    """Получить сервис извлечения решений."""
    return SolutionExtractorService()

def get_summary_service() -> TicketSummaryService:
    """Получить сервис суммирования тикетов."""
    return TicketSummaryService()


# Основные сервисы

def get_generation_service(
    knowledge_retrieval_service: KnowledgeRetrieverService = Depends(get_knowledge_retrieval_service)
) -> GenerationService:
    return GenerationService(knowledge_retriever=knowledge_retrieval_service)

def get_access_control_service(
    ticket_repository: TicketRepository = Depends(get_ticket_repository),
    operator_repository: OperatorRepository = Depends(get_operator_repository)
) -> AccessControlService:
    return AccessControlService(
        ticket_repository=ticket_repository,
        operator_repository=operator_repository
    )


def get_escalation_service(
    ticket_repository: TicketRepository = Depends(get_ticket_repository),
    chat_repository: ChatInstanceRepository = Depends(get_chat_repository),
    department_repository: DepartmentRepository = Depends(get_department_repository),
    socket_emitter: SocketEmitter = Depends(get_socket_emitter),
    classification_service: TicketClassificationService = Depends(get_classification_service),
    summary_service: TicketSummaryService = Depends(get_summary_service)
) -> EscalationService:
    return EscalationService(
        ticket_repository=ticket_repository,
        chat_instance_repository=chat_repository,
        department_repository=department_repository,
        socket_emitter=socket_emitter,
        classification_service=classification_service,
        summary_service=summary_service
    )

def get_ticket_service(
    ticket_repository: TicketRepository = Depends(get_ticket_repository),
    chat_instance_repository: ChatInstanceRepository = Depends(get_chat_repository),
    socket_emitter: SocketEmitter = Depends(get_socket_emitter),
    knowledge_ingestion_service: KnowledgeIngestionService = Depends(get_knowledge_ingestion_service),
    extraction_service: SolutionExtractorService = Depends(get_extraction_service)
) -> TicketService:
    return TicketService(
        ticket_repository=ticket_repository,
        chat_instance_repository=chat_instance_repository,
        socket_emitter=socket_emitter,
        solution_extractor=extraction_service,
        knowledge_ingestor=knowledge_ingestion_service
    )


def get_chat_core(
    chat_instance_repository: ChatInstanceRepository = Depends(get_chat_repository),
    ticket_repository: TicketRepository = Depends(get_ticket_repository),
    socket_emitter: SocketEmitter = Depends(get_socket_emitter),
    ticket_service: TicketService = Depends(get_ticket_service),
    escalation_service: EscalationService = Depends(get_escalation_service),
    generation_service: GenerationService = Depends(get_generation_service),
) -> ChatCore:
    return ChatCore(
        chat_instance_repository=chat_instance_repository,
        ticket_repository=ticket_repository,
        socket_emitter=socket_emitter,
        ticket_service=ticket_service,
        escalation_service=escalation_service,
        generation_service=generation_service,
    )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    auth_service: AuthService = Depends(get_auth_service)
) -> dict:
    token = credentials.credentials
    
    token_payload = auth_service.decode_token(token)
    
    if not token_payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    try:
        return {
            "id": UUID(token_payload["sub"]),
            "role": token_payload["role"]
        }
    except (KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token payload is invalid (missing sub or role)",
            headers={"WWW-Authenticate": "Bearer"},
        )
