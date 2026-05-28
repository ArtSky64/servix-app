"""Процессор для документов знаний, извлечённых из тикетов."""

from typing import List

from src.services.models import KnowledgeDocument
from src.services.knowledge.process.base_processor import KnowledgeDocumentProcessor


class TicketKnowledgeDocumentProcessor(KnowledgeDocumentProcessor):
    """Процессор знаний из тикетов (решения, извлечённые из тикетов)."""

    def process(self, knowledge_document: KnowledgeDocument) -> List[str]:
        """Обработать текст тикета.

        Аргументы:
            document_text: Текст тикета (проблема + решение)

        Возвращает:
            Список текстовых чанков
        """
        
        return [knowledge_document.content]
