from datetime import datetime
from uuid import UUID
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel, ConfigDict, Field

from src.enums import MessageSenderType, TicketStatus
from src.services.access_control import AccessControlService
from src.services.ticket import TicketService
from src.repositories import TicketRepository, ChatInstanceRepository
from src.dependencies import (
    get_ticket_service,
    get_ticket_repository,
    get_chat_repository,
    get_access_control_service,
    get_current_user
)

router = APIRouter(prefix="/api/v1/tickets", tags=["Tickets"])

class TicketCreateRequest(BaseModel):
    chat_instance_id: UUID

class TicketTransferRequest(BaseModel):
    department_id: UUID

class TicketPriorityRequest(BaseModel):
    priority: int = Field(ge=1, le=5)

class TicketNoteRequest(BaseModel):
    note: str = Field(max_length=5000)


class TicketResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    user_id: UUID
    chat_instance_id: UUID
    operator_id: UUID | None
    status: TicketStatus
    rating: int | None
    department_id: UUID | None
    summary: str | None
    priority: int | None
    note: str | None
    updated_at: datetime

class MessageResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    chat_instance_id: UUID
    sender_id: UUID
    sender_type: MessageSenderType
    text: str
    metadata: dict
    created_at: datetime


@router.post("", status_code=status.HTTP_201_CREATED, response_model=UUID)
async def create_ticket(
    current_user: dict = Depends(get_current_user),
    ticket_service: TicketService = Depends(get_ticket_service),
    access_control: AccessControlService = Depends(get_access_control_service)
):
    try:
        access_control.assert_is_user(current_user["role"])
        
        ticket_id = await ticket_service.create_ticket(
            user_id=current_user["id"]
        )
        return ticket_id
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.get("", response_model=List[TicketResponseSchema])
async def list_tickets(
    status_filter: Optional[str] = Query(None, alias="status"),
    priority_filter: Optional[int] = Query(None, alias="priority"),
    department_id: Optional[UUID] = Query(None, alias="department_id"),
    current_user: dict = Depends(get_current_user),
    ticket_service: TicketService = Depends(get_ticket_service),
    access_control: AccessControlService = Depends(get_access_control_service)
):
    if current_user["role"] == "operator":
        assert department_id
        await access_control.assert_can_access_department(current_user["id"], current_user["role"], department_id)
        return await ticket_service.list_for_operator(
            department_id=department_id,
            status=status_filter,
            priority=priority_filter
        )
    else:
        return await ticket_service.list_for_user(user_id=current_user["id"]) # TODO другая схема ответа для юзера


@router.get("/{id}/history", response_model=List[MessageResponseSchema])
async def get_ticket_history(
    id: UUID,
    current_user: dict = Depends(get_current_user),
    ticket_repository: TicketRepository = Depends(get_ticket_repository),
    chat_instance_repository: ChatInstanceRepository = Depends(get_chat_repository),
    access_control: AccessControlService = Depends(get_access_control_service)
):
    try:
        await access_control.assert_can_read_ticket(current_user["id"], current_user["role"], id)
        
        chat_instance_id = await ticket_repository.get_chat_instance_id(id)
        return await chat_instance_repository.get_history(chat_instance_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.post("/{id}/claim", status_code=status.HTTP_200_OK)
async def claim_ticket(
    id: UUID,
    current_user: dict = Depends(get_current_user),
    tickets_service: TicketService = Depends(get_ticket_service),
    access_control: AccessControlService = Depends(get_access_control_service)
):
    try:
        access_control.assert_is_operator(current_user["role"])
        # TODO: access_control.assert_can_claim_ticket
        
        await tickets_service.claim_ticket(id, current_user["id"])
        
        return {"status": "success", "message": "Ticket claimed successfully"}
    
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.post("/{id}/transfer", status_code=status.HTTP_200_OK)
async def transfer_ticket(
    id: UUID,
    body: TicketTransferRequest,
    current_user: dict = Depends(get_current_user),
    tickets_service: TicketService = Depends(get_ticket_service),
    access_control: AccessControlService = Depends(get_access_control_service)
):
    try:
        access_control.assert_is_operator(current_user["role"])
        # TODO: access_control.assert_can_transfer_ticket
        
        await tickets_service.transfer_ticket(id, body.department_id)

        return {"status": "success", "message": "Ticket transferred successfully"}
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.post("/{id}/priority", status_code=status.HTTP_200_OK)
async def change_ticket_priority(
    id: UUID,
    body: TicketPriorityRequest,
    current_user: dict = Depends(get_current_user),
    tickets_service: TicketService = Depends(get_ticket_service),
    access_control: AccessControlService = Depends(get_access_control_service)
):
    try:
        access_control.assert_is_operator(current_user["role"])
        # TODO: access_control.assert_can_set_priority
        
        await tickets_service.change_priority(id, body.priority)

        return {"status": "success", "message": "Priority updated successfully"}
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.post("/{id}/close", status_code=status.HTTP_200_OK)
async def close_ticket(
    id: UUID,
    current_user: dict = Depends(get_current_user),
    tickets_service: TicketService = Depends(get_ticket_service),
    access_control: AccessControlService = Depends(get_access_control_service)
):
    try:
        await access_control.assert_can_write_ticket(current_user["id"], current_user["role"], id)
        # TODO: access_control.assert_can_close_ticket

        await tickets_service.close_ticket(id)

        return {"status": "success", "message": "Ticket closed successfully"}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.post("/{id}/add_note", status_code=status.HTTP_200_OK)
async def add_ticket_note(
    id: UUID,
    body: TicketNoteRequest,
    current_user: dict = Depends(get_current_user),
    tickets_service: TicketService = Depends(get_ticket_service),
    access_control: AccessControlService = Depends(get_access_control_service)
):
    try:
        access_control.assert_is_operator(current_user["role"])
        # TODO: access_control.assert_can_add_note
        
        await tickets_service.add_note(id, body.note)
        
        return {"status": "success", "message": "Note added successfully"}
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
