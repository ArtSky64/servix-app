"""Сервис инжеста знаний для обработки и сохранения документов."""

from src.services.models import KnowledgeDocument
from src.services.knowledge.embeddings import EmbeddingService
from src.services.knowledge.vector_db import QdrantVectorDB
from src.services.knowledge.process.registry import ProcessorRegistry
from src.services.knowledge.process.generic_processor import GenericKnowledgeDocumentProcessor


class KnowledgeIngestionService:
    """Сервис для инжеста и обработки документов знаний."""

    def __init__(
        self,
        processor_registry: ProcessorRegistry,
        embedding_service: EmbeddingService,
        vector_db: QdrantVectorDB,
    ):
        """Инициализация сервиса инжеста.

        Аргументы:
            processor_registry: Реестр процессоров
            embedding_service: Сервис генерации эмбеддингов
            vector_db: Клиент векторной БД
        """
        self.processor_registry = processor_registry
        self.embedding_service = embedding_service
        self.vector_db = vector_db

        self._generic_processor = GenericKnowledgeDocumentProcessor()

    async def ingest(self, knowledge_document: KnowledgeDocument):
        """Инжест одного документа знаний.

        Аргументы:
            knowledge_document: Документ знаний
        """
        processor = self.processor_registry.get(knowledge_document.source_type)
        if not processor:
            processor = self._generic_processor

        chunks = processor.process(knowledge_document)

        await self.vector_db.insert_documents(chunks, knowledge_document.source_type) # TODO выполнять через AsyncThreadPoolExecutor или другой механизм для предотвращения блокировки
