"""Базовый модуль для источников знаний."""

from abc import ABC, abstractmethod
from typing import List
from dataclasses import dataclass
import logging


logger = logging.getLogger(__name__)


@dataclass
class KnowledgeSourceArticle:
    """Класс данных для статьи, полученной из источника знаний."""
    content: str
    source_type: str
    source_id: str = None
    title: str = None
    external_url: str = None
    metadata: dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class KnowledgeSource(ABC):
    """Абстрактный базовый класс для источников знаний."""

    @abstractmethod
    async def fetch(self) -> List[KnowledgeSourceArticle]:
        """Получить статьи из источника знаний.
        
        Возвращает:
            Список статей (KnowledgeSourceArticle)
        """
        pass

    def get_source_type(self) -> str:
        """Получить идентификатор типа источника.
        
        Возвращает:
            Имя типа источника
        """
        return self.__class__.__name__
