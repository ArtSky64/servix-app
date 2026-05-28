"""Абстрактный слой для работы с Qdrant векторной БД."""

from typing import List, Optional, Union
import uuid

from qdrant_client import AsyncQdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    SparseVectorParams,
    PointStruct,
    SparseVector,
    SparseIndexParams,
    FusionQuery,
    Fusion,
    Prefetch,
    Filter,
    FieldCondition,
    MatchValue
)
from sklearn.feature_extraction.text import HashingVectorizer

from src.services.knowledge.embeddings import EmbeddingService
from src.config import config


class QdrantVectorDB:
    # TODO убрать зависимость от EmbeddingService
    """Обертка вокруг клиента Qdrant векторной БД."""

    def __init__(self, embedding_service: EmbeddingService, url: str = config.QDRANT_URL):
        """Инициализация клиента Qdrant.
        
        Аргументы:
            url: URL сервера Qdrant
        """
        self.embedding_service = embedding_service
        self.url = url
        self.client = AsyncQdrantClient(url=url)
        self.collection_name = config.QDRANT_COLLECTION_NAME
        self.vector_size = config.QDRANT_VECTOR_SIZE

        self.sparse_vectorizer = HashingVectorizer(
            n_features=2**18,
            alternate_sign=False
        )
        
    async def create_collection(self):
        collections = await self.client.get_collections()
        names = [c.name for c in collections.collections]

        if self.collection_name in names:
            return

        await self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config={
                "dense": VectorParams(
                    size=self.vector_size,
                    distance=Distance.COSINE,
                )
            },
            sparse_vectors_config={
                "sparse": SparseVectorParams(
                    index=SparseIndexParams(
                        on_disk=False
                    )
                )
            }
        )

    def sparse_embedding(self, text: str):
        vec = self.sparse_vectorizer.transform([text])

        return SparseVector(
            indices=vec.indices.tolist(), # type: ignore
            values=vec.data.tolist() # type: ignore
        )
    
    def dense_embedding(self, text: Union[str, List[str]]):
        return self.embedding_service.embed_text(text).tolist()

    async def insert_documents(self, chunks: List[str], documents_type: str):
        points = []

        for chunk in chunks:
            dense_vector = self.dense_embedding(chunk)
            sparse_vector = self.sparse_embedding(chunk)

            points.append(
                PointStruct(
                    id=str(uuid.uuid4()),
                    vector={
                        "dense": dense_vector,
                        "sparse": sparse_vector
                    },
                    payload={
                        "text": chunk,
                        "type": documents_type
                    }
                )
            )

        await self.client.upsert(
            collection_name=self.collection_name,
            points=points,
        )

    async def search(
        self,
        query: str,
        limit: int = 5,
        prefetch_limit: int = 20,
        score_threshold: Optional[float] = None
    ):
        """
        Hybrid search: dense + sparse (RRF fusion)
        """

        dense_vector = self.dense_embedding(query)
        sparse_vector = self.sparse_embedding(query)

        result = await self.client.query_points(
            collection_name=self.collection_name,
            prefetch=[
                Prefetch(
                    query=dense_vector,
                    using="dense",
                    limit=prefetch_limit
                ),
                Prefetch(
                    query=sparse_vector,
                    using="sparse",
                    limit=prefetch_limit
                ),
            ],
            query=FusionQuery(
                fusion=Fusion.RRF
            ),
            limit=limit,
            score_threshold=score_threshold
        )

        return [
            {
                "id": point.id,
                "score": point.score,
                "text": point.payload.get("text"), # type: ignore
                "type": point.payload.get("type") # type: ignore
            }
            for point in result.points
        ]
    
    async def delete_by_type(
        self,
        document_type: str
    ) -> None:
        """
        Удаляет все точки с заданным payload.type
        """

        await self.client.delete(
            collection_name=self.collection_name,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="type",
                        match=MatchValue(value=document_type)
                    )
                ]
            )
        )

    async def close(self) -> None:
        """Закрытие соединения с Qdrant."""
        await self.client.close()
