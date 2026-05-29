"""Сервис поиска знаний."""

from typing import List, Dict, Any, Optional
import logging

from src.services.knowledge.vector_db import QdrantVectorDB
from src.config import config


logger = logging.getLogger(__name__)

class KnowledgeRetrieverService:
    """Сервис для поиска и извлечения знаний."""

    def __init__(
        self,
        vector_db: QdrantVectorDB
    ):
        """Инициализация сервиса поиска.
        
        Аргументы:
            vector_db: Клиент векторной БД
        """
        self.vector_db = vector_db

    async def retrieve(
        self,
        query: str,
        top_k: int = config.KNOWLEDGE_RETRIEVAL_TOP_K,
        score_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Найти релевантные чанки знаний по запросу.
        
        Аргументы:
            query: Текст запроса
            top_k: Количество возвращаемых результатов
            score_threshold: Порог релевантности
            
        Возвращает:
            Список словарей с информацией о релевантных чанках
        """
        search_results = await self.vector_db.search(
            query=query,
            limit=top_k,
            score_threshold=score_threshold
        )
        msg = ""
        for result in search_results:
            msg += f"[{result['score']}] {result['type']} {result['text'][:70]}\n"
        logger.info(f"Search results: {msg}")

        return search_results
