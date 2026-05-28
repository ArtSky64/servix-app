"""Сервис классификации тикетов с использованием LLM."""

import logging
import json
from typing import Optional
from enum import Enum

from src.config import config


logger = logging.getLogger(__name__)


class TicketCategory(str, Enum):
    """Категории классификации тикетов."""
    BUG = "bug"
    FEATURE_REQUEST = "feature_request"
    URGENT = "urgent"
    ESCALATION = "escalation"
    BILLING = "billing"
    GENERAL = "general"


class TicketClassificationService:
    """Сервис для классификации тикетов с использованием LLM."""

    def __init__(self, llm_provider: str):
        """Инициализация сервиса классификации.
        
        Аргументы:
            llm_provider: Провайдер LLM ('openai' или 'ollama')
        """
        self.llm_provider = llm_provider
        self._client = None
        #self._initialize_client()

    # def _initialize_client(self) -> None:
    #     """Инициализация клиента LLM."""
    #     if self.llm_provider == "openai":
    #         try:
    #             from openai import OpenAI
    #             self._client = OpenAI(api_key=config.LLM_API_KEY)
    #             logger.info("OpenAI client initialized for classification")
    #         except ImportError:
    #             logger.error("openai package not installed")
    #             raise
    #     else:
    #         logger.warning(f"LLM provider '{self.llm_provider}' not fully supported")

    async def classify(self, ticket_text: str) -> dict:
        """Классифицировать тикет по категориям.
        
        Аргументы:
            ticket_text: Текст тикета для классификации
            
        Возвращает:
            Словарь с полями 'category', 'confidence' и 'reasoning'
        """
        try:
            prompt = self._build_classification_prompt(ticket_text)
            response = self._client.chat.completions.create(
                model=config.LLM_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=config.LLM_TEMPERATURE,
                max_tokens=500,
                response_format={"type": "json_object"}
            )

            result_text = response.choices[0].message.content
            result = json.loads(result_text)

            logger.info(f"Classified ticket as: {result.get('category')}")
            return result

        except Exception as e:
            logger.error(f"Error classifying ticket: {e}")
            return {
                "category": TicketCategory.GENERAL,
                "confidence": 0.0,
                "reasoning": "Classification failed"
            }

    def _build_classification_prompt(self, ticket_text: str) -> str:
        """Построить подсказку для классификации для LLM.
        
        Аргументы:
            ticket_text: Текст тикета
            
        Возвращает:
            Строка-подсказка
        """
        categories_list = ", ".join([c.value for c in TicketCategory])

        return f"""Classify the following support ticket into one of these categories: {categories_list}

Ticket:
{ticket_text}

Respond in JSON format:
{{
    "category": "<one of the categories>",
    "confidence": <0.0-1.0>,
    "reasoning": "<brief explanation>"
}}

You must respond only with valid JSON, no other text."""
