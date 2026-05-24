"""Сервис для генерации векторных представлений текста."""

from typing import List, Optional
import logging
import numpy as np

from src.config import config


logger = logging.getLogger(__name__)


class EmbeddingService:
    """Сервис для генерации embeddings различными провайдерами."""

    def __init__(self, provider: str = config.EMBEDDING_PROVIDER, model: str = config.EMBEDDING_MODEL):
        """Инициализация сервиса embeddings.
        
        Аргументы:
            provider: Провайдер embeddings ('openai' или 'local')
            model: Имя модели для использования
        """
        self.provider = provider
        self.model = model
        self._client = None
        self._initialize_provider()

    def _initialize_provider(self) -> None:
        """Инициализация провайдера embeddings."""
        if self.provider == "openai":
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=config.LLM_API_KEY)
                logger.info(f"OpenAI embeddings инициализирован с моделью {self.model}")
            except ImportError:
                raise ImportError("openai package not installed")
        elif self.provider == "local":
            try:
                from sentence_transformers import SentenceTransformer
                self._client = SentenceTransformer(model)
                logger.info(f"Локальный embeddings инициализирован с моделью {self.model}")
            except ImportError:
                raise ImportError("sentence-transformers package not installed")
        else:
            raise ValueError(f"Unknown embedding provider: {self.provider}")

    async def embed_text(self, text: str) -> List[float]:
        """Генерация embedding для одного текста.
        
        Аргументы:
            text: Текст для embeddings
            
        Возвращает:
            Вектор embedding как список float
        """
        return (await self.embed_batch([text]))[0]

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Генерация embeddings для нескольких текстов.
        
        Аргументы:
            texts: Список текстов для embeddings
            
        Возвращает:
            Список векторов embeddings
        """
        if not texts:
            return []

        if self.provider == "openai":
            return await self._embed_batch_openai(texts)
        elif self.provider == "local":
            return await self._embed_batch_local(texts)

    async def _embed_batch_openai(self, texts: List[str]) -> List[List[float]]:
        """Генерация embeddings через OpenAI API."""
        try:
            response = self._client.embeddings.create(
                input=texts,
                model=self.model
            )
            embeddings = [item.embedding for item in response.data]
            logger.info(f"Сгенерировано {len(embeddings)} embeddings с OpenAI")
            return embeddings
        except Exception as e:
            logger.error(f"Error generating embeddings with OpenAI: {e}")
            raise

    async def _embed_batch_local(self, texts: List[str]) -> List[List[float]]:
        """Генерация embeddings с использованием локальной модели (sentence-transformers)."""
        try:
            embeddings = self._client.encode(texts, convert_to_tensor=False)
            # Конвертация numpy массивов в списки
            result = [embedding.tolist() if isinstance(embedding, np.ndarray) else embedding 
                     for embedding in embeddings]
            logger.info(f"Сгенерировано {len(result)} embeddings с локальной моделью")
            return result
        except Exception as e:
            logger.error(f"Error generating embeddings with local model: {e}")
            raise

    @property
    def embedding_dimension(self) -> int:
        """Получение размерности embeddings от этого сервиса."""
        if self.provider == "openai":
            if self.model == "text-embedding-3-small":
                return 1536
            elif self.model == "text-embedding-3-large":
                return 3072
            else:
                return 1536  # Default
        elif self.provider == "local":
            # Получение размерности из тестового embedding
            try:
                test_embedding = self._client.encode("test", convert_to_tensor=False)
                return len(test_embedding)
            except Exception as e:
                logger.error(f"Ошибка при получении размерности embedding: {e}")
                return config.QDRANT_VECTOR_SIZE
        return config.QDRANT_VECTOR_SIZE
