"""Процессор документов знаний из Confluence."""

import logging
import html
from typing import List
from bs4 import BeautifulSoup

from src.services.knowledge.process.base_processor import KnowledgeDocumentProcessor, ProcessorConfig


logger = logging.getLogger(__name__)


class ConfluenceKnowledgeDocumentProcessor(KnowledgeDocumentProcessor):
    """Процессор для страниц Confluence с HTML/markdown содержимым."""

    async def process(self, document_text: str) -> List[str]:
        """Обработать HTML/markdown содержимое Confluence и разбить на чанки.
        
        Аргументы:
            document_text: Сырой текст/HTML документа Confluence
            
        Возвращает:
            Список текстовых чанков
        """
        # Разобрать HTML при наличии
        try:
            soup = BeautifulSoup(document_text, 'html.parser')
            # Удалить теги script и style
            for element in soup(["script", "style"]):
                element.decompose()
            text = soup.get_text(separator="\n")
        except Exception as e:
            logger.warning(f"Failed to parse HTML, using raw text: {e}")
            text = document_text

        # Очистить текст
        text = html.unescape(text)
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        text = "\n".join(lines)

        # Разбить на чанки
        chunks = self._split_text(
            text,
            chunk_size=self.config.chunk_size,
            chunk_overlap=self.config.chunk_overlap
        )

        logger.info(f"Confluence processor created {len(chunks)} chunks")
        return chunks
