import asyncio
import logging
from collections.abc import AsyncIterator
from typing import List

from src.database.models import Message
from src.services.knowledge.retrieval import KnowledgeRetrieverService
from src.config import config


logger = logging.getLogger(__name__)


class GenerationService:
    """Сервис генерации ответов с опциональным RAG (retrieval-augmented generation)."""

    def __init__(self, knowledge_retriever: KnowledgeRetrieverService = None):
        """Инициализация сервиса генерации.

        Аргументы:
            knowledge_retriever: Необязательный сервис поиска знаний для RAG
        """
        self.knowledge_retriever = knowledge_retriever
        self._client = None
        self._initialize_client()

    def _initialize_client(self):
        """Инициализация клиента LLM."""
        try:
            from openai import OpenAI
            self._client = OpenAI(api_key=config.LLM_API_KEY)
            logger.info("OpenAI client initialized for generation")
        except ImportError:
            logger.error("openai package not installed")
            raise

    async def stream_answer(
        self,
        history: List[Message],
        use_knowledge: bool = True
    ) -> AsyncIterator[str]:
        """Сгенерировать ответ с опциональным добавлением знаний.

        Аргументы:
            history: История чата
            use_knowledge: Если True, выполнить поиск релевантных знаний для дополнения ответа

        Возвращает (Yield):
            Фрагменты текста ответа
        """
        # Построить историю разговора для LLM
        messages = await self._build_messages(history, use_knowledge)

        try:
            # Стримить ответ от LLM
            stream = self._client.chat.completions.create(
                model=config.LLM_MODEL,
                messages=messages,
                temperature=config.LLM_TEMPERATURE,
                max_tokens=config.LLM_MAX_TOKENS,
                stream=True
            )

            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
                    await asyncio.sleep(0.01)  # Небольшая пауза для реалистичного стриминга

        except Exception as e:
            logger.error(f"Error generating response: {e}")
            yield f"Error generating response: {str(e)}"

    async def _build_messages(self, history: List[Message], use_knowledge: bool) -> List[dict]:
        """Построить список сообщений для API LLM.

        Аргументы:
            history: История сообщений чата
            use_knowledge: Если True, дополнить контекстом знаний

        Возвращает:
            Список словарей сообщений для OpenAI API
        """
        messages = []

        # Системное сообщение с опциональным контекстом знаний
        system_message = "You are a helpful support assistant."

        if use_knowledge and self.knowledge_retriever and history:
            # Получить релевантные знания на основе последнего сообщения пользователя
            last_user_message = self._get_last_user_message(history)
            if last_user_message:
                knowledge_context = await self.knowledge_retriever.retrieve_context(
                    last_user_message,
                    top_k=3,
                    format_for_prompt=True
                )
                if knowledge_context:
                    system_message += f"\n\nUse the following knowledge base articles to help answer the user's question:\n{knowledge_context}"

        messages.append({"role": "system", "content": system_message})

        # Добавить историю разговора (преобразовать сообщения из БД в словари)
        for msg in history[-10:]:  # Хранить для контекста последние 10 сообщений
            role = "assistant" if msg.sender_type.value == "ai" else "user"
            messages.append({"role": role, "content": msg.text})

        return messages

    def _get_last_user_message(self, history: List[Message]) -> str:
        """Получить последнее сообщение пользователя из истории.
        
        Аргументы:
            history: История чата
            
        Возвращает:
            Текст последнего сообщения пользователя или пустую строку
        """
        for msg in reversed(history):
            if msg.sender_type.value == "user":
                return msg.text
        return ""
