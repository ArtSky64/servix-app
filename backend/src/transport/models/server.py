from enum import Enum
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel

from src.enums import MessageSenderType, TicketStatus


class UIActionType(str, Enum):
    RESOLUTION_REQUEST = "RESOLUTION_REQUEST"
    RATING_REQUEST = "RATING_REQUEST"

class MessagePayload(BaseModel):
    ticket_id: UUID
    message_id: UUID
    sender_type: MessageSenderType
    text: str

class StreamChunkPayload(BaseModel):
    ticket_id: UUID
    message_id: UUID
    chunk: str
    is_final: bool = False
    metadata: Optional[Dict[str, Any]] = None

class UIActionPayload(BaseModel):
    ticket_id: UUID
    action_type: UIActionType


class TicketUpdatePayload(BaseModel):
    ticket_id: UUID
    status: Optional[TicketStatus] = None
    last_message: Optional[str] = None
    assigned_operator_id: Optional[UUID] = None
    priority: Optional[int] = None
    department: Optional[str] = None
    summary: Optional[str] = None

class ErrorPayload(BaseModel):
    message: str