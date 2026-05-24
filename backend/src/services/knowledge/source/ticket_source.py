"""Источник знаний из тикетов."""

import logging
from typing import List

from src.database.models import Ticket
from src.enums import TicketStatus
from src.services.knowledge.source.base import KnowledgeSource, KnowledgeSourceArticle


logger = logging.getLogger(__name__)


class TicketKnowledgeSource(KnowledgeSource):
    """Извлекает знания из решённых тикетов."""

    async def fetch(self) -> List[KnowledgeSourceArticle]:
        """Получить решённые тикеты и извлечь из них знания.

        Возвращает:
            Список объектов KnowledgeSourceArticle, собранных из закрытых тикетов
        """
        articles = []

        try:
            # Получить закрытые/решённые тикеты с положительными оценками
            completed_tickets = await Ticket.filter(
                status=TicketStatus.CLOSED,
                rating__gte=4  # Только решения с высокой оценкой
            ).prefetch_related("chat_instance", "chat_instance__messages")

            for ticket in completed_tickets:
                try:
                    # Объединить краткое описание тикета и сообщения в единый текст решения
                    content = await self._build_ticket_content(ticket)

                    if content:
                        article = KnowledgeSourceArticle(
                            content=content,
                            source_type="ticket",
                            source_id=str(ticket.id),
                            title=ticket.summary or "Ticket Solution",
                            external_url=None,
                            metadata={
                                "ticket_id": str(ticket.id),
                                "rating": ticket.rating,
                                "created_at": ticket.created_at.isoformat() if hasattr(ticket, 'created_at') else None
                            }
                        )
                        articles.append(article)

                except Exception as e:
                    logger.warning(f"Failed to process ticket {ticket.id}: {e}")
                    continue

            logger.info(f"Extracted {len(articles)} solutions from tickets")
            return articles

        except Exception as e:
            logger.error(f"Error fetching ticket solutions: {e}")
            raise

    async def _build_ticket_content(self, ticket: Ticket) -> str:
        """Собрать контент знаний из тикета.

        Аргументы:
            ticket: Экземпляр модели Ticket

        Возвращает:
            Объединённый текст тикета (описание проблемы и решение)
        """
        parts = []

        # Добавить краткое описание
        if ticket.summary:
            parts.append(f"Summary: {ticket.summary}")

        # Добавить описание проблемы из чата (первое сообщение)
        if ticket.chat_instance and ticket.chat_instance.messages:
            first_message = ticket.chat_instance.messages[0]
            if first_message.text:
                parts.append(f"\nProblem:\n{first_message.text}")

        # Добавить заметку о решении
        if ticket.note:
            parts.append(f"\nResolution:\n{ticket.note}")

        return "\n".join(parts)
