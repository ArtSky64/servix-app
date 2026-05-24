"""Модуль конфигурации приложения."""

import os
from typing import Optional


class Config:
    """Конфигурация приложения."""

    # База данных
    DATABASE_URL: str = os.getenv("DATABASE_URL", "asyncpg://postgres:superpassword@localhost:5432/helpdesk")

    # Векторная база данных (Qdrant)
    QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    QDRANT_API_KEY: Optional[str] = os.getenv("QDRANT_API_KEY")
    QDRANT_COLLECTION_NAME: str = "knowledge"
    QDRANT_VECTOR_SIZE: int = 1536  # Для embeddings OpenAI

    # Эмбеддинги
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
    EMBEDDING_PROVIDER: str = os.getenv("EMBEDDING_PROVIDER", "openai")  # openai или local

    # Конфигурация LLM
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "openai")  # openai или ollama
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-3.5-turbo")
    LLM_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    LLM_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 2000

    # Конфигурация Ollama (для локального LLM)
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

    # Интеграция Confluence
    CONFLUENCE_URL: Optional[str] = os.getenv("CONFLUENCE_URL")
    CONFLUENCE_USERNAME: Optional[str] = os.getenv("CONFLUENCE_USERNAME")
    CONFLUENCE_API_TOKEN: Optional[str] = os.getenv("CONFLUENCE_API_TOKEN")

    # Управление знаниями
    KNOWLEDGE_CHUNK_SIZE: int = int(os.getenv("KNOWLEDGE_CHUNK_SIZE", "1000"))
    KNOWLEDGE_CHUNK_OVERLAP: int = int(os.getenv("KNOWLEDGE_CHUNK_OVERLAP", "200"))
    KNOWLEDGE_RETRIEVAL_TOP_K: int = int(os.getenv("KNOWLEDGE_RETRIEVAL_TOP_K", "5"))

    # JWT
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "your-secret-key")
    JWT_ALGORITHM: str = "HS256"

    # Приложение
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")


config = Config()
