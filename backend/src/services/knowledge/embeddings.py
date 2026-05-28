"""Сервис для генерации векторных представлений текста."""

from typing import List, Union
import numpy as np

from sentence_transformers import SentenceTransformer

from src.config import config


class EmbeddingService:
    """Сервис для генерации embeddings различными провайдерами."""

    def __init__(self, model: str = config.EMBEDDING_MODEL):
        """Инициализация сервиса embeddings.
        
        Аргументы:
            model: Имя модели для использования
        """
        self.model = model
        self._client = SentenceTransformer(self.model)

    def embed_text(self, chunks: Union[str, List[str]]) -> np.ndarray:
        """Генерация embedding для одного текста.
        
        Аргументы:
            chunks: Строка или список строк
            
        Возвращает:
            Вектор(ы) np.ndarray
        """
        return self._client.encode(
            chunks,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False
        )
