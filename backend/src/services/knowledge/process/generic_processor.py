"""Универсальный процессор для неизвестных типов документов."""

import logging
from typing import List

from src.services.knowledge.process.base_processor import KnowledgeDocumentProcessor, ProcessorConfig


logger = logging.getLogger(__name__)


class GenericKnowledgeDocumentProcessor(KnowledgeDocumentProcessor):
    """Универсальный процессор для неизвестных или несфокусированных типов документов."""

    async def process(self, document_text: str) -> List[str]:
        """Обработать общий текст документа и разбить на чанки.
        
        Аргументы:
            document_text: Сырой текст документа
            
        Возвращает:
            Список текстовых чанков
        """
        if not document_text or not document_text.strip():
            return []

        # Простейшее разбиение текста на чанки
        chunks = self._split_text(
            document_text,
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap
        )

        logger.info(f"Generic processor created {len(chunks)} chunks")
        return chunks
