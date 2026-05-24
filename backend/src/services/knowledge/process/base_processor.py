"""Базовый класс для обработчиков документов знаний."""

from abc import ABC, abstractmethod
from typing import List, Dict, Any
from dataclasses import dataclass
import logging


logger = logging.getLogger(__name__)


@dataclass
class ProcessorConfig:
    """Конфигурация для обработчика документов."""
    chunk_size: int = 1000
    chunk_overlap: int = 200


class KnowledgeDocumentProcessor(ABC):
    """Абстрактный базовый класс для обработки документов знаний на chunks."""

    def __init__(self, config: ProcessorConfig = None):
        """Инициализация процессора.
        
        Аргументы:
            config: Конфигурация процессора
        """
        self.config = config or ProcessorConfig()

    @abstractmethod
    async def process(self, document_text: str) -> List[str]:
        """Обработка текста документа на chunks.
        
        Аргументы:
            document_text: Сырой текст документа для обработки
            
        Возвращает:
            Список текстовых chunks
        """
        pass

    def _split_text(self, text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
        """Разделение текста на chunks с опциональным перекрытием.
        
        Аргументы:
            text: Текст для разделения
            chunk_size: Размер каждого chunk в символах
            chunk_overlap: Количество перекрывающихся символов между chunks
            
        Возвращает:
            Список текстовых chunks
        """
        if not text or chunk_size <= 0:
            return [text] if text else []

        chunks = []
        start = 0

        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            chunks.append(chunk.strip())

            # Сместить начальную позицию (учитывая перекрытие)
            start = end - chunk_overlap

        return [chunk for chunk in chunks if chunk]  # Удаление пустых чанков

    def get_processor_type(self) -> str:
        """Получение идентификатора типа для этого процессора.
        
        Возвращает:
            Имя типа процессора
        """
        return self.__class__.__name__
