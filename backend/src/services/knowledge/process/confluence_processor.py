"""Процессор документов знаний из Confluence."""

from typing import List

from markdownify import markdownify

from src.services.models import KnowledgeDocument
from src.services.knowledge.process.base_processor import KnowledgeDocumentProcessor


class ConfluenceKnowledgeDocumentProcessor(KnowledgeDocumentProcessor):
    """Процессор для страниц Confluence."""

    def process(self, knowledge_document: KnowledgeDocument) -> List[str]:
        """Обработать содержимое Confluence.
        
        Аргументы:
            knowledge_document: Документ знаний
            
        Возвращает:
            Список текстовых чанков
        """

        md_text = markdownify(knowledge_document.content)
        result = f"# {knowledge_document.title}\n\n{md_text}"

        return [result]
