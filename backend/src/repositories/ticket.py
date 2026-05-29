from uuid import UUID
from typing import List, Optional

from src.database.models import Ticket, TicketStatus

class TicketRepository:
    async def create_ticket(self, chat_instance_id: UUID, user_id: UUID) -> UUID:
        ticket = await Ticket.create(
            chat_instance_id=chat_instance_id,
            user_id=user_id,
            status=TicketStatus.AI_ACTIVE
        )
        return ticket.id

    async def get_ticket(self, ticket_id: UUID) -> Optional[Ticket]:
        return await Ticket.get_or_none(id=ticket_id).prefetch_related("user", "operator", "department")

    async def get_chat_instance_id(self, ticket_id: UUID) -> UUID:
        ticket = await Ticket.get(id=ticket_id).values("chat_instance_id")
        return ticket["chat_instance_id"]

    async def set_status(self, ticket_id: UUID, status: str):
        await Ticket.filter(id=ticket_id).update(status=status)

    async def get_status(self, ticket_id: UUID) -> str:
        ticket = await Ticket.get(id=ticket_id).values("status")
        return ticket["status"]

    async def set_department(self, ticket_id: UUID, department_id: UUID):
        await Ticket.filter(id=ticket_id).update(department_id=department_id)

    async def get_department(self, ticket_id: UUID) -> Optional[UUID]:
        ticket = await Ticket.get(id=ticket_id).values("department_id")
        return ticket.get("department_id")

    async def set_priority(self, ticket_id: UUID, priority: int):
        await Ticket.filter(id=ticket_id).update(priority=priority)

    async def set_summary(self, ticket_id: UUID, summary: str):
        await Ticket.filter(id=ticket_id).update(summary=summary)

    async def assign_operator(self, ticket_id: UUID, operator_id: Optional[UUID]):
        await Ticket.filter(id=ticket_id).update(operator_id=operator_id)

    async def set_rating(self, ticket_id: UUID, rating: int):
        await Ticket.filter(id=ticket_id).update(rating=rating)

    async def add_note(self, ticket_id: UUID, note: str):
        await Ticket.filter(id=ticket_id).update(note=note)

    async def list_for_operator(
        self, 
        department_id: UUID,
        status: Optional[str] = None, 
        priority: Optional[int] = None, 
        sort_by: str = "updated_at",
        order: str = "desc"
    ) -> List[Ticket]:
        query = Ticket.filter(department_id=department_id)
        
        if status:
            query = query.filter(status=status)
        if priority:
            query = query.filter(priority=priority)
            
        direction = "" if order == "asc" else "-"
        return await query.order_by(f"{direction}{sort_by}").prefetch_related("user", "department")

    async def list_for_user(self, user_id: UUID) -> List[Ticket]:
        return await Ticket.filter(user_id=user_id).order_by("-updated_at")
