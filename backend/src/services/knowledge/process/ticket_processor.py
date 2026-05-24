"""Процессор для документов знаний, извлечённых из тикетов."""

import logging
from typing import List

from src.services.knowledge.process.base_processor import KnowledgeDocumentProcessor, ProcessorConfig


logger = logging.getLogger(__name__)


class TicketKnowledgeDocumentProcessor(KnowledgeDocumentProcessor):
    """Процессор знаний из тикетов (решения, извлечённые из тикетов)."""

    async def process(self, document_text: str) -> List[str]:
        """Обработать текст тикета и разбить на чанки.

        Для тикетов обычно сохраняем решение как один чанк,
        но можем разделить при большом объёме.

        Аргументы:
            document_text: Текст тикета (проблема + решение)

        Возвращает:
            Список текстовых чанков
        """
        if not document_text or not document_text.strip():
            return []

        # Разбить на логические секции, если слишком длинно
        chunks = self._split_text(
            document_text,
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap
        )

        logger.info(f"Ticket processor created {len(chunks)} chunks")
        return chunks
