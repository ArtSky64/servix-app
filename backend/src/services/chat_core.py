import asyncio
from uuid import UUID, uuid4
from typing import Optional

from src.services.ticket import TicketService
from src.services.escalation import EscalationService
from src.services.generation import GenerationService
from src.repositories import ChatInstanceRepository, TicketRepository
from src.database.models import TicketStatus
from src.enums import MessageSenderType
from src.constants import SYSTEM_MESSAGE_ID, AI_MESSAGE_ID
from src.transport.socket_emitter import SocketEmitter
from src.transport.rooms import ChatRooms
from src.transport.models.server import (
    MessagePayload, 
    StreamChunkPayload, 
    UIActionPayload,
    UIActionType
)


class ChatCore:
    def __init__(
        self, 
        chat_instance_repository: ChatInstanceRepository, 
        ticket_repository: TicketRepository, 
        socket_emitter: SocketEmitter, 
        ticket_service: TicketService,
        escalation_service: EscalationService,
        generation_service: GenerationService,
    ):
        self.chat_instance_repository = chat_instance_repository
        self.ticket_repository = ticket_repository
        self.socket_emitter = socket_emitter
        self.ticket_service = ticket_service
        self.escalation_service = escalation_service
        self.generation_service = generation_service

    async def save_and_send_message(
        self, 
        ticket_id: UUID, 
        chat_instance_id: UUID,
        text: str, 
        sender_id: UUID, 
        sender_type: MessageSenderType,
        metadata: Optional[dict] = None
    ):
        db_msg = await self.chat_instance_repository.add_message(
            chat_instance_id=chat_instance_id,
            sender_id=sender_id,
            sender_type=sender_type,
            text=text,
            metadata=metadata
        )
        payload = MessagePayload(
            ticket_id=ticket_id,
            message_id=db_msg.id,
            sender_type=sender_type,
            text=db_msg.text
        )

        await self.socket_emitter.send_chat_message(ChatRooms.ticket(ticket_id), payload)
        return db_msg

    async def handle_client_joined(self, ticket_id: UUID):
        chat_instance_id = await self.ticket_repository.get_chat_instance_id(ticket_id)
        history = await self.chat_instance_repository.get_history(chat_instance_id)
        
        if not history:
            await self.save_and_send_message(
                ticket_id=ticket_id,
                chat_instance_id=chat_instance_id,
                text="Здравствуйте! Опишите вашу проблему.",
                sender_id=AI_MESSAGE_ID,
                sender_type=MessageSenderType.AI
            )

    async def handle_user_message(self, ticket_id: UUID, text: str, user_id: UUID):
        chat_instance_id = await self.ticket_repository.get_chat_instance_id(ticket_id)
        ticket = await self.ticket_repository.get_ticket(ticket_id)
        if not ticket:
            print("Тикет не найден")  # TODO: обработать отсутствующий тикет
            return

        await self.save_and_send_message(
            ticket_id=ticket_id,
            chat_instance_id=chat_instance_id,
            text=text,
            sender_id=user_id,
            sender_type=MessageSenderType.USER
        )

        if ticket.status == TicketStatus.AI_ACTIVE:
            asyncio.create_task(self._generate_ai_response(ticket_id, chat_instance_id))

    async def handle_operator_message(self, ticket_id: UUID, text: str, operator_id: UUID):
        chat_instance_id = await self.ticket_repository.get_chat_instance_id(ticket_id)
        
        await self.save_and_send_message(
            ticket_id=ticket_id,
            chat_instance_id=chat_instance_id,
            text=text,
            sender_id=operator_id,
            sender_type=MessageSenderType.OPERATOR
        )

    async def handle_resolution(self, ticket_id: UUID, is_resolved: bool):
        if is_resolved:
            chat_instance_id = await self.ticket_repository.get_chat_instance_id(ticket_id)
            await self.save_and_send_message(
                ticket_id=ticket_id,
                chat_instance_id=chat_instance_id,
                text="Тикет закрыт пользователем.",
                sender_id=SYSTEM_MESSAGE_ID,
                sender_type=MessageSenderType.SYSTEM
            )
            await self.ticket_service.close_ticket(ticket_id)
        else:
            await self.escalation_service.escalate(ticket_id)


    async def _generate_ai_response(self, ticket_id: UUID, chat_instance_id: UUID):
        try:
            history = await self.chat_instance_repository.get_history(chat_instance_id)
            message_id = uuid4() # TODO
            
            full_message = ""
            problem_solved = False
            requires_escalation = False
            async for chunk in self.generation_service.stream_answer(history):
                if isinstance(chunk, str):
                    await self.socket_emitter.send_stream_chunk(
                        room=ChatRooms.ticket(ticket_id),
                        payload=StreamChunkPayload(ticket_id=ticket_id, message_id=message_id, chunk=chunk)
                    )
                else:
                    await self.socket_emitter.send_stream_chunk(
                        room=ChatRooms.ticket(ticket_id),
                        payload=StreamChunkPayload(ticket_id=ticket_id, message_id=message_id, chunk="", is_final=True)
                    )
                    full_message = chunk["full_message"]
                    problem_solved = chunk["problem_solved"]
                    requires_escalation = chunk["requires_escalation"]

            await self.chat_instance_repository.add_message(
                chat_instance_id=chat_instance_id,
                sender_id=AI_MESSAGE_ID,
                sender_type=MessageSenderType.AI,
                text=full_message,
                message_id=message_id
            )

            if requires_escalation:
                await self.escalation_service.escalate(ticket_id)
            elif problem_solved:
                await self.socket_emitter.send_ui_action(
                    room=ChatRooms.ticket(ticket_id),
                    payload=UIActionPayload(ticket_id=ticket_id, action_type=UIActionType.RESOLUTION_REQUEST)
                )

        except Exception as e:
            print(e)
            # Игнорируем ошибку генерации, можно логировать или обрабатывать дальше
            pass
            # print(f"[Ошибка генерации ИИ] {e}")
            # await self.save_and_send_message(
            #     ticket_id=ticket_id,
            #     chat_instance_id=chat_instance_id,
            #     text="Извините, произошла ошибка при генерации ответа. Переключаю на оператора.",
            #     sender_id=SYSTEM_MESSAGE_ID,
            #     sender_type=MessageSenderType.SYSTEM
            # )
            # await self.ticket_service.transfer_ticket(ticket_id, department_id=None)
