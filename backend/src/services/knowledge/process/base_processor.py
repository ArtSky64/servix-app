"""Базовый класс для обработчиков документов знаний."""

from abc import ABC, abstractmethod
from typing import List

from src.services.models import KnowledgeDocument



class KnowledgeDocumentProcessor(ABC):
    """Абстрактный базовый класс для обработки документов знаний на chunks."""

    @abstractmethod
    def process(self, knowledge_document: KnowledgeDocument) -> List[str]:
        """Обработка текста документа на chunks.
        
        Аргументы:
            knowledge_document: Документ знаний
            
        Возвращает:
            Список текстовых чанков
        """
        pass
