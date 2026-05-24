"""Реестр процессоров документов знаний."""

from typing import Dict, Type, Optional
import logging

from src.services.knowledge.process.base_processor import KnowledgeDocumentProcessor


logger = logging.getLogger(__name__)


class ProcessorRegistry:
    """Реестр для управления процессорами документов знаний."""

    def __init__(self):
        """Инициализация реестра процессоров."""
        self._processors: Dict[str, Type[KnowledgeDocumentProcessor]] = {}

    def register(self, document_type: str, processor_class: Type[KnowledgeDocumentProcessor]) -> None:
        """Зарегистрировать процессор для типа документа.
        
        Аргументы:
            document_type: Идентификатор типа документа
            processor_class: Класс процессора для регистрации
        """
        if not issubclass(processor_class, KnowledgeDocumentProcessor):
            raise TypeError(f"{processor_class} must be a subclass of KnowledgeDocumentProcessor")
        
        self._processors[document_type] = processor_class
        logger.info(f"Registered processor '{processor_class.__name__}' for type '{document_type}'")

    def get(self, document_type: str) -> Optional[Type[KnowledgeDocumentProcessor]]:
        """Получить класс процессора для типа документа.
        
        Аргументы:
            document_type: Идентификатор типа документа
            
        Возвращает:
            Класс процессора или None, если не найден
        """
        return self._processors.get(document_type)

    def is_registered(self, document_type: str) -> bool:
        """Проверить, зарегистрирован ли процессор для данного типа документа.
        
        Аргументы:
            document_type: Идентификатор типа документа
            
        Возвращает:
            True, если процессор зарегистрирован
        """
        return document_type in self._processors

    def list_processors(self) -> Dict[str, Type[KnowledgeDocumentProcessor]]:
        """Получить все зарегистрированные процессоры.
        
        Возвращает:
            Словарь тип_документа -> класс процессора
        """
        return self._processors.copy()


# Глобальный экземпляр реестра
_registry = ProcessorRegistry()


def get_registry() -> ProcessorRegistry:
    """Получить глобальный реестр процессоров."""
    return _registry
