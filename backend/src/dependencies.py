from uuid import UUID
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import socketio

from src.services.ticket import TicketService
from src.services.chat_core import ChatCore
from src.services.escalation import EscalationService
from src.services.generation import GenerationService
from src.services.access_control import AccessControlService
from src.services.auth import AuthService
from src.repositories import UserRepository, OperatorRepository, TicketRepository, ChatInstanceRepository, DepartmentRepository
from src.transport.socket_emitter import SocketEmitter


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


def get_generation_service() -> GenerationService:
    return GenerationService()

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
    socket_emitter: SocketEmitter = Depends(get_socket_emitter)
) -> EscalationService:
    return EscalationService(
        ticket_repository=ticket_repository,
        chat_instance_repository=chat_repository,
        department_repository=department_repository,
        socket_emitter=socket_emitter,
        classification_service=None,
        summary_service=None
    )

def get_ticket_service(
    ticket_repository: TicketRepository = Depends(get_ticket_repository),
    chat_instance_repository: ChatInstanceRepository = Depends(get_chat_repository),
    socket_emitter: SocketEmitter = Depends(get_socket_emitter)
) -> TicketService:
    return TicketService(
        ticket_repository=ticket_repository,
        chat_instance_repository=chat_instance_repository,
        socket_emitter=socket_emitter,
        solution_extractor=None,
        knowledge_ingestor=None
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
