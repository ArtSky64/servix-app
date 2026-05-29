from uuid import UUID
from typing import List, Optional

from src.database.models import ChatInstance, Message
from src.enums import MessageSenderType

class ChatInstanceRepository:
    async def create_chat_instance(self, user_id: UUID) -> UUID:
        chat_instance = await ChatInstance.create(user_id=user_id)
        return chat_instance.id

    async def add_message(
        self, 
        chat_instance_id: UUID, 
        sender_id: UUID, 
        sender_type: MessageSenderType, 
        text: str, 
        metadata: Optional[dict] = None,
        message_id: Optional[UUID] = None
    ) -> Message:
        if message_id:
            message = await Message.create(
                message_id=message_id,
                chat_instance_id=chat_instance_id,
                sender_id=sender_id,
                sender_type=sender_type,
                text=text,
                metadata=metadata or {}
            )
        else:
            message = await Message.create(
                chat_instance_id=chat_instance_id,
                sender_id=sender_id,
                sender_type=sender_type,
                text=text,
                metadata=metadata or {}
            )
        return message

    async def get_history(self, chat_instance_id: UUID) -> List[Message]:
        return await Message.filter(
            chat_instance_id=chat_instance_id
        ).order_by("created_at")

    async def get_chat_instance(self, chat_instance_id: UUID) -> ChatInstance:
        return await ChatInstance.get(id=chat_instance_id)
