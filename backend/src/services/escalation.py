import asyncio
import traceback
import logging
from uuid import UUID

from src.repositories import TicketRepository, ChatInstanceRepository, DepartmentRepository
from src.database.models import TicketStatus
from src.transport.socket_emitter import SocketEmitter
from src.transport.rooms import ChatRooms
from src.transport.models.server import TicketUpdatePayload, MessagePayload
from src.enums import MessageSenderType
from src.constants import SYSTEM_MESSAGE_ID
from src.services.ai_analysis.classification import TicketClassificationService
from src.services.ai_analysis.summary import TicketSummaryService


logger = logging.getLogger(__name__)


class EscalationService:
    def __init__(
        self,
        ticket_repository: TicketRepository,
        chat_instance_repository: ChatInstanceRepository,
        department_repository: DepartmentRepository,
        socket_emitter: SocketEmitter,
        classification_service: TicketClassificationService,
        summary_service: TicketSummaryService
    ):
        self.ticket_repository = ticket_repository
        self.chat_instance_repository = chat_instance_repository
        self.department_repository = department_repository
        self.socket_emitter = socket_emitter
        self.classification_service = classification_service
        self.summary_service = summary_service
        
    async def escalate(self, ticket_id: UUID) -> None:
        """Эскалировать тикет с помощью классификации и суммаризации на базе ИИ."""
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
            chat_text = "\n".join([f"{msg.sender_type.value}: {msg.text}" for msg in chat_history])
            
            # Запустить классификацию и суммаризацию параллельно
            try:
                classification_result, summary = await asyncio.gather(
                    self.classification_service.classify(chat_text),
                    self.summary_service.summarize(chat_text)
                )
            except Exception as e:
                logger.error(f"Error during AI analysis for ticket {ticket_id}: {e}", exc_info=True)
                classification_result = {"category": "general"}
                summary = "Unable to generate summary"

            # Отобразить категорию в отдел
            category = classification_result.get("category", "general")
            department_name = self._map_category_to_department(category)
            
            department = await self.department_repository.get_by_name(department_name)
            if not department:
                logger.warning(f"Department '{department_name}' not found, using 'general'")
                department = await self.department_repository.get_by_name("general")
                if not department:
                    logger.error("General department not found")
                    return
            
            # Определить приоритет на основе категории
            priority = self._map_category_to_priority(category)

            # Update ticket
            await self.ticket_repository.set_department(ticket_id, department.id)
            await self.ticket_repository.set_priority(ticket_id, priority)
            await self.ticket_repository.set_summary(ticket_id, summary)
            await self.ticket_repository.set_status(ticket_id, TicketStatus.PENDING_OPERATOR)

            # Отправить обновление в отдел
            ticket_update = TicketUpdatePayload(
                ticket_id=ticket_id,
                status=TicketStatus.PENDING_OPERATOR,
                priority=priority,
                department=department_name,
                summary=summary
            )
            await self.socket_emitter.send_ticket_update(ChatRooms.department(department.id), ticket_update)
            
            logger.info(f"Escalated ticket {ticket_id} to department '{department_name}' with priority {priority}")

        except Exception as e:
            logger.error(f"Error during escalation for ticket {ticket_id}: {e}")
            traceback.print_exc()

    def _map_category_to_department(self, category: str) -> str:
        """Отобразить категорию тикета в название отдела.

        Аргументы:
            category: Категория тикета

        Возвращает:
            Название отдела
        """
        mapping = {
            "bug": "technical",
            "feature_request": "product",
            "billing": "billing",
            "urgent": "urgent",
            "escalation": "escalation"
        }
        return mapping.get(category, "general")

    def _map_category_to_priority(self, category: str) -> int:
        """Отобразить категорию тикета в уровень приоритета.

        Аргументы:
            category: Категория тикета

        Возвращает:
            Значение приоритета (больше = выше срочность)
        """
        mapping = {
            "urgent": 5,
            "bug": 4,
            "escalation": 4,
            "feature_request": 2,
            "billing": 3,
            "general": 1
        }
        return mapping.get(category, 1)