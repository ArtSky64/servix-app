"""Базовый модуль для источников знаний."""

from abc import ABC, abstractmethod
from typing import List

from src.services.models import KnowledgeDocument


class KnowledgeSource(ABC):
    """Абстрактный базовый класс для источников знаний."""

    @abstractmethod
    async def fetch(self) -> List[KnowledgeDocument]:
        """Получить статьи из источника знаний.
        
        Возвращает:
            Список статей (KnowledgeDocument)
        """
        pass