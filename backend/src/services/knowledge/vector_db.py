"""Абстрактный слой для работы с Qdrant векторной БД."""

from typing import List, Dict, Optional, Any
import logging
from qdrant_client import AsyncQdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

from src.config import config


logger = logging.getLogger(__name__)


class QdrantVectorDB:
    """Обертка вокруг клиента Qdrant векторной БД."""

    def __init__(self, url: str = config.QDRANT_URL, api_key: Optional[str] = config.QDRANT_API_KEY):
        """Инициализация клиента Qdrant.
        
        Аргументы:
            url: URL сервера Qdrant
            api_key: API ключ для аутентификации (опционально)
        """
        self.url = url
        self.api_key = api_key
        self.client = AsyncQdrantClient(url=url, api_key=api_key, prefer_grpc=False)
        self.collection_name = config.QDRANT_COLLECTION_NAME
        self.vector_size = config.QDRANT_VECTOR_SIZE

    async def initialize_collection(self) -> None:
        """Инициализация или проверка существования коллекции."""
        try:
            # Попытка получить информацию о коллекции
            await self.client.get_collection(self.collection_name)
            logger.info(f"Коллекция '{self.collection_name}' уже существует")
        except Exception as e:
            # Коллекция не существует, создаем ее
            logger.info(f"Создание коллекции '{self.collection_name}'")
            await self.client.recreate_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(size=self.vector_size, distance=Distance.COSINE),
            )
            logger.info(f"Коллекция '{self.collection_name}' успешно создана")

    async def upsert_vectors(
        self,
        points: List[Dict[str, Any]],
        collection_name: Optional[str] = None
    ) -> None:
        """Добавление/обновление векторов в коллекции.
        
        Аргументы:
            points: Список словарей с ключами 'id', 'vector' и 'payload'
            collection_name: Имя коллекции (используется default если None)
        """
        collection_name = collection_name or self.collection_name
        
        qdrant_points = [
            PointStruct(
                id=int(point["id"]),
                vector=point["vector"],
                payload=point.get("payload", {})
            )
            for point in points
        ]
        
        await self.client.upsert(
            collection_name=collection_name,
            points=qdrant_points
        )
        logger.info(f"Добавлено {len(qdrant_points)} векторов в '{collection_name}'")

    async def search(
        self,
        query_vector: List[float],
        top_k: int = 5,
        collection_name: Optional[str] = None,
        score_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Поиск похожих векторов.
        
        Аргументы:
            query_vector: Вектор запроса
            top_k: Количество результатов для возврата
            collection_name: Имя коллекции (используется default если None)
            score_threshold: Минимальный порог схожести
            
        Возвращает:
            Список результатов с id, score и payload
        """
        collection_name = collection_name or self.collection_name
        
        results = await self.client.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=top_k,
            score_threshold=score_threshold,
            query_filter=None,
        )
        
        return [
            {
                "id": result.id,
                "score": result.score,
                "payload": result.payload
            }
            for result in results
        ]

    async def delete(
        self,
        point_ids: List[int],
        collection_name: Optional[str] = None
    ) -> None:
        """Удаление векторов по ID.
        
        Аргументы:
            point_ids: Список ID векторов для удаления
            collection_name: Имя коллекции (используется default если None)
        """
        collection_name = collection_name or self.collection_name
        
        await self.client.delete(
            collection_name=collection_name,
            points_selector=point_ids
        )
        logger.info(f"Удалено {len(point_ids)} векторов из '{collection_name}'")

    async def delete_collection(self, collection_name: Optional[str] = None) -> None:
        """Удаление всей коллекции.
        
        Аргументы:
            collection_name: Имя коллекции (используется default если None)
        """
        collection_name = collection_name or self.collection_name
        
        await self.client.delete_collection(collection_name)
        logger.info(f"Коллекция '{collection_name}' удалена")

    async def get_collection_info(self, collection_name: Optional[str] = None) -> Dict[str, Any]:
        """Получение информации о коллекции.
        
        Аргументы:
            collection_name: Имя коллекции (используется default если None)
            
        Возвращает:
            Словарь с информацией о коллекции
        """
        collection_name = collection_name or self.collection_name
        
        collection_info = await self.client.get_collection(collection_name)
        return {
            "name": collection_name,
            "vectors_count": collection_info.vectors_count,
            "points_count": collection_info.points_count,
        }

    async def close(self) -> None:
        """Закрытие соединения с Qdrant."""
        await self.client.close()
