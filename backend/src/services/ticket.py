import asyncio
import logging
from uuid import UUID

from src.transport.models.server import MessagePayload, TicketUpdatePayload, UIActionPayload, UIActionType
from src.transport.socket_emitter import SocketEmitter
from src.transport.rooms import ChatRooms
from src.repositories import TicketRepository, ChatInstanceRepository
from src.enums import MessageSenderType, TicketStatus
from src.constants import SYSTEM_MESSAGE_ID
from src.database.models import KnowledgeArticle
from src.services.knowledge.ingestion import KnowledgeIngestionService
from src.services.ai_analysis.extraction import SolutionExtractorService


logger = logging.getLogger(__name__)


class TicketService:
    def __init__(
        self, 
        ticket_repository: TicketRepository, 
        chat_instance_repository: ChatInstanceRepository, 
        socket_emitter: SocketEmitter, 
        solution_extractor: SolutionExtractorService, 
        knowledge_ingestor: KnowledgeIngestionService
    ):
        self.ticket_repository = ticket_repository
        self.chat_instance_repository = chat_instance_repository
        self.socket_emitter = socket_emitter
        self.solution_extractor = solution_extractor
        self.knowledge_ingestor = knowledge_ingestor

    async def create_ticket(self, user_id: UUID) -> UUID:
        chat_instance_id = await self.chat_instance_repository.create_chat_instance(user_id)
        ticket_id = await self.ticket_repository.create_ticket(chat_instance_id, user_id)
        
        return ticket_id

    async def close_ticket(self, ticket_id: UUID):
        await self.ticket_repository.set_status(ticket_id, TicketStatus.CLOSED)

        await self.socket_emitter.send_ui_action(
            room=ChatRooms.ticket(ticket_id),
            payload=UIActionPayload(ticket_id=ticket_id, action_type=UIActionType.RATING_REQUEST)
        )

        asyncio.create_task(self._process_knowledge_extraction(ticket_id))

    async def _process_knowledge_extraction(self, ticket_id: UUID):
        """Извлечь решение из тикета и добавить в базу знаний."""
        try:
            logger.info(f"Starting knowledge extraction for ticket {ticket_id}")
            
            # Получить тикет и историю чата
            ticket = await self.ticket_repository.get_ticket(ticket_id)
            if not ticket:
                logger.warning(f"Ticket {ticket_id} not found")
                return

            chat_instance_id = await self.ticket_repository.get_chat_instance_id(ticket_id)
            chat_history = await self.chat_instance_repository.get_history(chat_instance_id)
            
            # Объединить информацию из тикета и историю чата в один текст
            ticket_text = self._build_ticket_text(ticket, chat_history)
            
            # Извлечь решение с помощью LLM
            extracted_solution = await self.solution_extractor.extract(ticket_text)
            
            if extracted_solution and extracted_solution.confidence > 0.5:
                # Создать статью знаний из извлеченного решения
                knowledge_article = await KnowledgeArticle.create(
                    title=f"Solution from Ticket {ticket_id}",
                    content=extracted_solution.solution_description,
                    source_type="ticket",
                    source_id=str(ticket_id),
                    metadata={
                        "ticket_id": str(ticket_id),
                        "problem": extracted_solution.problem_description,
                        "keywords": extracted_solution.keywords,
                        "confidence": extracted_solution.confidence
                    }
                )
                
                # Инжектировать в базу знаний
                await self.knowledge_ingestor.ingest(knowledge_article)
                logger.info(f"Successfully extracted and ingested knowledge from ticket {ticket_id}")
            else:
                logger.info(f"Извлечение решения не удалось или низкая уверенность для тикета {ticket_id}")
                
        except Exception as e:
            logger.error(f"Error during knowledge extraction for ticket {ticket_id}: {e}", exc_info=True)

    def _build_ticket_text(self, ticket, chat_history) -> str:
        """Собрать объединённый текст из тикета и истории чата."""
        parts = []
        
        if ticket.summary:
            parts.append(f"Summary: {ticket.summary}")
        
        if ticket.note:
            parts.append(f"Resolution: {ticket.note}")
        
        # Add chat messages
        for msg in chat_history:
            parts.append(f"{msg.sender_type.value}: {msg.text}")
        
        return "\n".join(parts)

    async def claim_ticket(self, ticket_id: UUID, operator_id: UUID):
        await self.ticket_repository.assign_operator(ticket_id, operator_id)
        await self.ticket_repository.set_status(ticket_id, TicketStatus.OPERATOR_ACTIVE)
        department_id = await self.ticket_repository.get_department(ticket_id)
        if not department_id:
            raise Exception("Ticket has no department")  # TODO: обработать отсутствие отдела у тикета
        
        ticket_update_payload = TicketUpdatePayload(
            ticket_id=ticket_id, 
            status=TicketStatus.OPERATOR_ACTIVE,
            assigned_operator_id=operator_id
        )

        chat_message_payload = MessagePayload(
            ticket_id=ticket_id,
            message_id=SYSTEM_MESSAGE_ID,
            sender_type=MessageSenderType.SYSTEM,
            text=f"Оператор {operator_id} подключился"
        )


        await self.socket_emitter.send_ticket_update(ChatRooms.department(department_id), ticket_update_payload)
        await self.socket_emitter.send_chat_message(ChatRooms.ticket(ticket_id), chat_message_payload)

    async def transfer_ticket(self, ticket_id: UUID, department_id: UUID):
        await self.ticket_repository.set_department(ticket_id, department_id)
        await self.ticket_repository.assign_operator(ticket_id, None)
        await self.ticket_repository.set_status(ticket_id, TicketStatus.PENDING_OPERATOR)
        
        payload = TicketUpdatePayload(
            ticket_id=ticket_id,
            status=TicketStatus.PENDING_OPERATOR,
            department=str(department_id)
        )

        await self.socket_emitter.send_ticket_update(ChatRooms.department(department_id), payload)

    async def rate_service(self, ticket_id: UUID, rating: int):
        await self.ticket_repository.set_rating(ticket_id, rating)

    async def change_priority(self, ticket_id: UUID, priority: int):
        await self.ticket_repository.set_priority(ticket_id, priority)

        payload = TicketUpdatePayload(
            ticket_id=ticket_id,
            priority=priority
        )

        await self.socket_emitter.send_ticket_update(ChatRooms.department(ticket_id), payload)

    async def add_note(self, ticket_id: UUID, text: str):
        await self.ticket_repository.add_note(ticket_id, text)

    async def get_ticket(self, ticket_id: UUID):
        return await self.ticket_repository.get_ticket(ticket_id)

    async def list_for_operator(self, **kwargs):
        return await self.ticket_repository.list_for_operator(**kwargs)

    async def list_for_user(self, user_id: UUID):
        return await self.ticket_repository.list_for_user(user_id)
