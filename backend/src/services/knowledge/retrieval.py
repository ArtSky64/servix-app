"""Сервис поиска знаний для семантического поиска и дополнения контекста."""

import logging
from typing import List, Optional
from dataclasses import dataclass

from src.database.models import KnowledgeChunk, KnowledgeEmbedding
from src.services.knowledge.embeddings import EmbeddingService
from src.services.knowledge.vector_db import QdrantVectorDB
from src.config import config


logger = logging.getLogger(__name__)


@dataclass
class RetrievalResult:
    """Результат поиска по базе знаний."""
    chunk_id: str
    chunk_text: str
    article_id: str
    source_type: str
    relevance_score: float
    metadata: dict


class KnowledgeRetrieverService:
    """Сервис для семантического поиска и извлечения знаний."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_db: QdrantVectorDB
    ):
        """Инициализация сервиса поиска.
        
        Аргументы:
            embedding_service: Сервис генерации эмбеддингов
            vector_db: Клиент векторной БД
        """
        self.embedding_service = embedding_service
        self.vector_db = vector_db

    async def retrieve(
        self,
        query: str,
        top_k: int = config.KNOWLEDGE_RETRIEVAL_TOP_K,
        score_threshold: Optional[float] = None
    ) -> List[RetrievalResult]:
        """Найти релевантные чанки знаний по запросу.
        
        Аргументы:
            query: Текст запроса
            top_k: Количество возвращаемых результатов
            score_threshold: Порог релевантности
            
        Возвращает:
            Список объектов RetrievalResult, отсортированных по релевантности
        """
        try:
            logger.info(f"Retrieving knowledge for query: '{query}'")

            # Сгенерировать эмбеддинг для запроса
            query_vector = await self.embedding_service.embed_text(query)

            # Поиск в векторной базе
            search_results = await self.vector_db.search(
                query_vector=query_vector,
                top_k=top_k,
                score_threshold=score_threshold
            )

            if not search_results:
                logger.info(f"No results found for query: '{query}'")
                return []

            # Получить полную информацию по чанкам из базы данных
            results = await self._enrich_search_results(search_results)

            # Ранжировать результаты
            ranked_results = self._rank_results(results, query)

            logger.info(f"Retrieved {len(ranked_results)} knowledge chunks for query")
            return ranked_results

        except Exception as e:
            logger.error(f"Error retrieving knowledge: {e}", exc_info=True)
            return []

    async def _enrich_search_results(
        self,
        search_results: List[dict]
    ) -> List[RetrievalResult]:
        """Обогатить результаты поиска информацией из базы данных.
        
        Аргументы:
            search_results: Сырые результаты поиска из векторной БД
            
        Возвращает:
            Список объектов RetrievalResult
        """
        results = []

        for result in search_results:
            try:
                chunk_id = result.get("payload", {}).get("chunk_id")

                if chunk_id:
                    # Получить чанк из базы данных
                    chunk = await KnowledgeChunk.get(id=chunk_id).prefetch_related("article")

                    if chunk:
                        enriched_result = RetrievalResult(
                            chunk_id=str(chunk.id),
                            chunk_text=chunk.chunk_text,
                            article_id=str(chunk.article.id),
                            source_type=chunk.article.source_type,
                            relevance_score=result.get("score", 0.0),
                            metadata={
                                "chunk_index": chunk.chunk_index,
                                "source_id": chunk.article.source_id,
                                "external_url": chunk.article.external_url,
                                "title": chunk.article.title
                            }
                        )
                        results.append(enriched_result)

            except Exception as e:
                logger.warning(f"Error enriching result: {e}")
                continue

        return results

    def _rank_results(
        self,
        results: List[RetrievalResult],
        query: str
    ) -> List[RetrievalResult]:
        """Ранжировать и убрать дубликаты из результатов.
        
        Аргументы:
            results: Результаты поиска для ранжирования
            query: Оригинальный запрос (для контекста)
            
        Возвращает:
            Отсортированный список уникальных результатов
        """
        # Удалить дубликаты по статье (оставить результат с наивысшим скором для каждой статьи)
        article_results = {}

        for result in results:
            if result.article_id not in article_results:
                article_results[result.article_id] = result
            else:
                # Оставить результат с более высоким скором
                if result.relevance_score > article_results[result.article_id].relevance_score:
                    article_results[result.article_id] = result

        # Сортировать по скору релевантности
        ranked = sorted(
            article_results.values(),
            key=lambda r: r.relevance_score,
            reverse=True
        )

        return ranked

    async def retrieve_context(
        self,
        query: str,
        top_k: int = 3,
        format_for_prompt: bool = True
    ) -> str:
        """Получить знания и отформатировать как контекст для LLM.
        
        Аргументы:
            query: Текст запроса
            top_k: Количество результатов для извлечения
            format_for_prompt: Если True, форматировать для подсказки LLM
            
        Возвращает:
            Отформатированная строка контекста
        """
        results = await self.retrieve(query, top_k=top_k)

        if not results:
            return ""

        if format_for_prompt:
            return self._format_for_llm_prompt(results)
        else:
            return self._format_plain(results)

    def _format_for_llm_prompt(self, results: List[RetrievalResult]) -> str:
        """Отформатировать результаты для подсказки LLM.
        
        Аргументы:
            results: Результаты поиска
            
        Возвращает:
            Отформатированная строка контекста
        """
        if not results:
            return ""

        context_parts = [
            "# Relevant Knowledge Base Articles:\n"
        ]

        for i, result in enumerate(results, 1):
            context_parts.append(f"\n## Source {i}: {result.metadata.get('title', 'Unknown')}")
            context_parts.append(f"**Type**: {result.source_type}")
            context_parts.append(f"**Relevance**: {result.relevance_score:.2%}")

            if result.metadata.get("external_url"):
                context_parts.append(f"**URL**: {result.metadata['external_url']}")

            context_parts.append(f"\n{result.chunk_text}\n")

        return "\n".join(context_parts)

    def _format_plain(self, results: List[RetrievalResult]) -> str:
        """Отформатировать результаты в виде простого текста.
        
        Аргументы:
            results: Результаты поиска
            
        Возвращает:
            Отформатированная строка контекста
        """
        if not results:
            return ""

        parts = []
        for result in results:
            parts.append(f"[{result.source_type.upper()}] {result.metadata.get('title', 'Unknown')}")
            parts.append(result.chunk_text)
            parts.append("")

        return "\n".join(parts)
