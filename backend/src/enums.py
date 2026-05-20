from enum import Enum


class TicketStatus(str, Enum):
    AI_ACTIVE = "ai_active"
    ROUTING = "routing"
    PENDING_OPERATOR = "pending_operator"
    OPERATOR_ACTIVE = "operator_active"
    CLOSED = "closed"


class MessageSenderType(str, Enum):
    USER = "user"
    AI = "ai"
    OPERATOR = "operator"
    SYSTEM = "system"


