"""Сервис инжеста знаний для обработки и сохранения документов."""

import logging
from typing import List, Optional
from uuid import uuid4
import asyncio

from src.database.models import KnowledgeArticle, KnowledgeChunk, KnowledgeEmbedding
from src.services.knowledge.embeddings import EmbeddingService
from src.services.knowledge.vector_db import QdrantVectorDB
from src.services.knowledge.process.registry import get_registry
from src.services.knowledge.process.base_processor import KnowledgeDocumentProcessor, ProcessorConfig
from src.services.knowledge.process.generic_processor import GenericKnowledgeDocumentProcessor
from src.config import config


logger = logging.getLogger(__name__)


class KnowledgeIngestionService:
    """Сервис для инжеста и обработки документов знаний."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_db: QdrantVectorDB,
        processor_config: Optional[ProcessorConfig] = None
    ):
        """Инициализация сервиса инжеста.

        Аргументы:
            embedding_service: Сервис для генерации эмбеддингов
            vector_db: Клиент векторной БД
            processor_config: Конфигурация процессоров документов
        """
        self.embedding_service = embedding_service
        self.vector_db = vector_db
        self.processor_config = processor_config or ProcessorConfig(
            chunk_size=config.KNOWLEDGE_CHUNK_SIZE,
            chunk_overlap=config.KNOWLEDGE_CHUNK_OVERLAP
        )
        self.registry = get_registry()

    async def ingest(self, article: KnowledgeArticle) -> Optional[str]:
        """Инжест одного документа знаний.

        Аргументы:
            article: Экземпляр модели KnowledgeArticle для инжеста

        Возвращает:
            ID статьи при успехе, иначе None
        """
        try:
            logger.info(f"Starting ingestion for article {article.id} (source: {article.source_type})")

            # Получить подходящий процессор
            processor = await self._get_processor(article.source_type)

            # Разбить документ на чанки
            chunk_texts = await processor.process(article.content)
            if not chunk_texts:
                logger.warning(f"Для статьи {article.id} чанки не сгенерированы")
                return None

            # Создать записи чанков в базе данных
            chunks = await self._create_chunks(article, chunk_texts)
            logger.info(f"Created {len(chunks)} chunks for article {article.id}")

            # Сгенерировать эмбеддинги и сохранить в векторную БД
            await self._embed_and_store_chunks(chunks)
            logger.info(f"Successfully ingested article {article.id}")

            return str(article.id)

        except Exception as e:
            logger.error(f"Error ingesting article {article.id}: {e}", exc_info=True)
            return None

    async def ingest_batch(self, articles: List[KnowledgeArticle]) -> List[str]:
        """Пакетный инжест нескольких статей параллельно.

        Аргументы:
            articles: Список экземпляров KnowledgeArticle для инжеста

        Возвращает:
            Список ID успешно проинжеченных статей
        """
        logger.info(f"Starting batch ingestion of {len(articles)} articles")

        tasks = [self.ingest(article) for article in articles]
        results = await asyncio.gather(*tasks, return_exceptions=False)

        successful_ids = [article_id for article_id in results if article_id is not None]
        logger.info(f"Batch ingestion complete: {len(successful_ids)}/{len(articles)} successful")

        return successful_ids

    async def _get_processor(self, source_type: str) -> KnowledgeDocumentProcessor:
        """Получить процессор по типу источника.

        Аргументы:
            source_type: Тип источника документа

        Возвращает:
            Инстанцированный процессор
        """
        processor_class = self.registry.get(source_type)

        if processor_class is None:
            logger.warning(f"Для '{source_type}' не найден регистрированный процессор, используется generic")
            processor_class = GenericKnowledgeDocumentProcessor

        return processor_class(self.processor_config)

    async def _create_chunks(
        self,
        article: KnowledgeArticle,
        chunk_texts: List[str]
    ) -> List[KnowledgeChunk]:
        """Создать записи чанков в базе данных.

        Аргументы:
            article: Родительская статья
            chunk_texts: Список текстов чанков

        Возвращает:
            Список созданных экземпляров KnowledgeChunk
        """
        chunks = []

        for chunk_index, chunk_text in enumerate(chunk_texts):
                chunk = await KnowledgeChunk.create(
                id=uuid4(),
                article=article,
                chunk_text=chunk_text,
                chunk_index=chunk_index,
                    token_count=len(chunk_text.split()),  # Приблизительная оценка числа токенов
                metadata={
                    "chunk_index": chunk_index,
                    "char_length": len(chunk_text)
                }
            )
            chunks.append(chunk)

        return chunks

    async def _embed_and_store_chunks(self, chunks: List[KnowledgeChunk]) -> None:
        """Сгенерировать эмбеддинги и сохранить в векторной БД.

        Аргументы:
            chunks: Список чанков для эмбеддинга
        """
        if not chunks:
            return

        # Извлечь тексты для пакетного эмбеддинга
        chunk_texts = [chunk.chunk_text for chunk in chunks]

        try:
            # Сгенерировать эмбеддинги пакетно
            vectors = await self.embedding_service.embed_batch(chunk_texts)
            logger.info(f"Generated embeddings for {len(vectors)} chunks")

            # Подготовить точки для Qdrant
            points = []
            embeddings_to_save = []

            for chunk, vector in zip(chunks, vectors):
                point_id = int(uuid4().int % 2**63)  # Преобразовать UUID в числовой ID для Qdrant

                # Создать запись эмбеддинга
                embedding = await KnowledgeEmbedding.create(
                    id=uuid4(),
                    chunk=chunk,
                    vector=vector,
                    embedding_model=self.embedding_service.model,
                    embedding_model_version="1.0",
                    qdrant_point_id=point_id,
                    metadata={
                        "model": self.embedding_service.model,
                        "vector_size": len(vector)
                    }
                )
                embeddings_to_save.append(embedding)

                # Подготовить точку для Qdrant
                points.append({
                    "id": point_id,
                    "vector": vector,
                    "payload": {
                        "chunk_id": str(chunk.id),
                        "article_id": str(chunk.article.id),
                        "source_type": chunk.article.source_type,
                        "chunk_text": chunk.chunk_text[:500],  # Сохранять отрывок
                        "chunk_index": chunk.chunk_index
                    }
                })

            # Upsert в Qdrant
            if points:
                await self.vector_db.upsert_vectors(points)
                logger.info(f"Upserted {len(points)} vectors to Qdrant")

        except Exception as e:
            logger.error(f"Ошибка при эмбеддинге/сохранении чанков: {e}", exc_info=True)
            raise
