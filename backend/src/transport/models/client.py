from uuid import UUID

from pydantic import BaseModel, Field

class JoinTicketPayload(BaseModel):
    ticket_id: UUID 

class JoinDepartmentPayload(BaseModel):
    department_id: UUID

class SendMessagePayload(BaseModel):
    ticket_id: UUID
    text: str = Field(max_length=2000)

class AnswerResolutionPayload(BaseModel):
    ticket_id: UUID
    is_resolved: bool

class AnswerRatingPayload(BaseModel):
    ticket_id: UUID
    rating: int = Field(ge=1, le=5)
