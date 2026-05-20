import asyncio
import traceback
from uuid import UUID

from src.repositories import TicketRepository, ChatInstanceRepository, DepartmentRepository
from src.database.models import TicketStatus
from src.transport.socket_emitter import SocketEmitter
from src.transport.rooms import ChatRooms
from src.transport.models.server import TicketUpdatePayload, MessagePayload
from src.enums import MessageSenderType
from src.constants import SYSTEM_MESSAGE_ID


class EscalationService:
    def __init__(
        self,
        ticket_repository: TicketRepository,
        chat_instance_repository: ChatInstanceRepository,
        department_repository: DepartmentRepository,
        socket_emitter: SocketEmitter,
        classification_service,
        summary_service
    ):
        self.ticket_repository = ticket_repository
        self.chat_instance_repository = chat_instance_repository
        self.department_repository = department_repository
        self.socket_emitter = socket_emitter
        self.classification_service = classification_service
        self.summary_service = summary_service
        
    async def escalate(self, ticket_id: UUID) -> None:
        try:
            await self.ticket_repository.set_status(ticket_id, TicketStatus.ROUTING)

            chat_instance_id = await self.ticket_repository.get_chat_instance_id(ticket_id)
            
            db_msg = await self.chat_instance_repository.add_message(
                chat_instance_id=chat_instance_id,
                sender_id=SYSTEM_MESSAGE_ID,
                sender_type=MessageSenderType.SYSTEM,
                text="Позвали оператора"
            )

            message_payload = MessagePayload(
                message_id=db_msg.id,
                ticket_id=ticket_id,
                text=db_msg.text,
                sender_type=MessageSenderType.SYSTEM
            )

            await self.socket_emitter.send_chat_message(ChatRooms.ticket(ticket_id), message_payload)

            chat_history = await self.chat_instance_repository.get_history(chat_instance_id)
            department_names = await self.department_repository.get_all_names()

            # classification_task = self.classification_service.classify(chat_history, department_names)
            # summary_task = self.summary_service.generate(chat_history)

            # try:
            #     classification, summary = await asyncio.gather(classification_task, summary_task)
            # except Exception as e:
            #     print(f"Error during escalation for ticket {ticket_id}: {e}")
            #     return # TODO
            department_name = "general"
            department = await self.department_repository.get_by_name(department_name)
            if not department:
                print("Department not found") # TODO
                return
            
            priority = 2
            summary = "Test summary"

            await self.ticket_repository.set_department(ticket_id, department.id)
            await self.ticket_repository.set_priority(ticket_id, priority)
            await self.ticket_repository.set_summary(ticket_id, summary)

            await self.ticket_repository.set_status(ticket_id, TicketStatus.PENDING_OPERATOR)

            ticket_update = TicketUpdatePayload(
                ticket_id=ticket_id,
                status=TicketStatus.PENDING_OPERATOR,
                priority=priority,
                department=department_name,
                summary=summary
            )
            await self.socket_emitter.send_ticket_update(ChatRooms.department(department.id), ticket_update)

        except Exception as e:
            traceback.print_exc()