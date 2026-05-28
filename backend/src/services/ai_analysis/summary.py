"""Сервис суммирования тикетов с использованием LLM."""

import logging
from typing import Optional

from src.config import config


logger = logging.getLogger(__name__)


class TicketSummaryService:
    """Сервис суммирования тикетов с использованием LLM."""

    def __init__(self, llm_provider: str):
        """Инициализация сервиса суммирования.
        
        Аргументы:
            llm_provider: Провайдер LLM ('openai' или 'ollama')
        """
        self.llm_provider = llm_provider
        self._client = None
        self._max_summary_length = 200  # слов
        #self._initialize_client()

    # def _initialize_client(self) -> None:
    #     """Инициализация клиента LLM."""
    #     if self.llm_provider == "openai":
    #         try:
    #             from openai import OpenAI
    #             self._client = OpenAI(api_key=config.LLM_API_KEY)
    #             logger.info("OpenAI client initialized for summarization")
    #         except ImportError:
    #             logger.error("openai package not installed")
    #             raise
    #     else:
    #         logger.warning(f"LLM provider '{self.llm_provider}' not fully supported")

    async def summarize(self, ticket_text: str, max_length: Optional[int] = None) -> str:
        """Суммировать текст тикета.
        
        Аргументы:
            ticket_text: Содержимое тикета для суммаризации
            max_length: Максимальная длина резюме в словах
            
        Возвращает:
            Строка-резюме
        """
        max_length = max_length or self._max_summary_length

        try:
            prompt = self._build_summary_prompt(ticket_text, max_length)
            response = self._client.chat.completions.create(
                model=config.LLM_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.5,  # Ниже для более стабильных суммаризаций
                max_tokens=500
            )

            summary = response.choices[0].message.content.strip()
            logger.info(f"Generated summary ({len(summary.split())} words)")
            return summary

        except Exception as e:
            logger.error(f"Error summarizing ticket: {e}")
            return ""

    def _build_summary_prompt(self, ticket_text: str, max_length: int) -> str:
        """Построить подсказку для суммаризации для LLM.
        
        Аргументы:
            ticket_text: Текст тикета
            max_length: Максимальная длина резюме в словах
            
        Возвращает:
            Строка-подсказка
        """
        return f"""Summarize the following support ticket in {max_length} words or less.
Focus on the main problem and resolution.

Ticket:
{ticket_text}

Summary:"""
