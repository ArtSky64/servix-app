"""Реестр процессоров документов знаний."""

from typing import Dict, Optional

from src.services.knowledge.process.base_processor import KnowledgeDocumentProcessor


class ProcessorRegistry:
    """Реестр для управления процессорами документов знаний."""

    def __init__(self):
        """Инициализация реестра процессоров."""
        self._processors: Dict[str, KnowledgeDocumentProcessor] = {}

    def register(self, document_type: str, processor_class: KnowledgeDocumentProcessor) -> None:
        """Зарегистрировать процессор для типа документа.
        
        Аргументы:
            document_type: Идентификатор типа документа
            processor_class: Класс процессора для регистрации
        """
        
        self._processors[document_type] = processor_class

    def get(self, document_type: str) -> Optional[KnowledgeDocumentProcessor]:
        """Получить класс процессора для типа документа.
        
        Аргументы:
            document_type: Идентификатор типа документа
            
        Возвращает:
            Класс процессора или None, если не найден
        """
        return self._processors.get(document_type)
