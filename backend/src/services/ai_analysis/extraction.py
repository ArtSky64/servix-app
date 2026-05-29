"""Сервис извлечения решений из тикетов с использованием LLM."""

import logging
import json
from typing import Optional

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from src.config import config


logger = logging.getLogger(__name__)


class SolutionExtractorService:
    """Сервис извлечения решений из тикетов с использованием LLM."""

    def __init__(self, api_key: Optional[str] = config.LLM_API_KEY, model: str = config.LLM_MODEL, llm_temperature: float = config.LLM_TEMPERATURE):
        """Инициализация сервиса извлечения."""
        if not api_key:
            raise ValueError("LLM_API_KEY is not set")
        
        self._client = ChatOpenAI(
            api_key=api_key, # type: ignore
            base_url="https://openrouter.ai/api/v1",
            model=model,
            streaming=True,
            temperature=llm_temperature,
            model_kwargs={
                "response_format": {"type": "json_object"}
            },
            extra_body={
                "reasoning": {"enabled": False}
            },
            default_headers={
                "HTTP-Referer": "https://localhost"
            }
        )

    async def extract(self, ticket_text: str) -> Optional[str]:
        """Извлечь решение из текста тикета.
        
        Аргументы:
            ticket_text: Содержимое тикета
            
        Возвращает:
            str или None, если извлечение не удалось
        """
        try:
            prompt = self._build_extraction_prompt(ticket_text)
            messages = [
                HumanMessage(content=prompt)
            ]

            response = await self._client.ainvoke(messages)

            response_json = json.loads(response.text)
            if response_json["extracted"]:
                logger.info(f"Extracted solution: {response_json['problem_and_solution']}")
                return response_json["problem_and_solution"]

        except Exception as e:
            logger.error(f"Error extracting solution: {e}")
            return None

    def _build_extraction_prompt(self, ticket_text: str) -> str:
        """Построить подсказку для извлечения решения для LLM.
        
        Аргументы:
            ticket_text: Текст тикета
        """
        return f"""Извлеки проблему и решение из этого тикета поддержки.

Текст тикета:
{ticket_text}

Отвечай строго в валидном формате JSON соответствующего этой схеме:
{{"problem_and_solution": "<проблема и решение>", "extracted": <true|false>}}

Если в тикете нету чистой проблемы и решения к ней, то поставь extracted в false иначе true."""
