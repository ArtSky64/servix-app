"""Модуль конфигурации приложения."""

import os
from typing import Optional


class Config:
    """Конфигурация приложения."""

    # База данных
    DATABASE_URL: str = os.getenv("DATABASE_URL", "asyncpg://postgres:superpassword@localhost:5432/helpdesk")

    # Векторная база данных (Qdrant)
    QDRANT_URL: str = os.getenv("QDRANT_URL", "http://localhost:6333")
    QDRANT_COLLECTION_NAME: str = "knowledge"
    QDRANT_VECTOR_SIZE: int = 1024

    # Эмбеддинги
    EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3")

    # Конфигурация LLM
    LLM_MODEL: str = os.getenv("LLM_MODEL", "qwen/qwen3.5-9b")
    LLM_API_KEY: Optional[str] = os.getenv("OPENROUTER_API_KEY")
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 2000

    # Интеграция Confluence
    CONFLUENCE_URL: Optional[str] = os.getenv("CONFLUENCE_URL")
    CONFLUENCE_USERNAME: Optional[str] = os.getenv("CONFLUENCE_USERNAME")
    CONFLUENCE_API_TOKEN: Optional[str] = os.getenv("CONFLUENCE_API_TOKEN")
    CONFLUENCE_SPACE: Optional[str] = os.getenv("CONFLUENCE_SPACE")

    # Управление знаниями
    KNOWLEDGE_RETRIEVAL_TOP_K: int = int(os.getenv("KNOWLEDGE_RETRIEVAL_TOP_K", "5"))

    # JWT
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "your-secret-key")
    JWT_ALGORITHM: str = "HS256"

    # Приложение
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")


config = Config()
