"""Универсальный процессор для неизвестных типов документов."""

from typing import List

from src.services.models import KnowledgeDocument
from src.services.knowledge.process.base_processor import KnowledgeDocumentProcessor


class GenericKnowledgeDocumentProcessor(KnowledgeDocumentProcessor):
    """Универсальный процессор для неизвестных типов документов."""

    def process(self, knowledge_document: KnowledgeDocument) -> List[str]:
        """Обработать общий текст документа и разбить на чанки.
        
        Аргументы:
            knowledge_document: Документ знаний
            
        Возвращает:
            Список текстовых чанков
        """
        
        return [f"{knowledge_document.title}\n{knowledge_document.content}"]
