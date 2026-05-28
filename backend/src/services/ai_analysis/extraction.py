"""Сервис извлечения решений из тикетов с использованием LLM."""

import logging
import json
from typing import Optional
from dataclasses import dataclass

from src.config import config


logger = logging.getLogger(__name__)


@dataclass
class ExtractedSolution:
    """Извлечённое решение из тикета."""
    problem_description: str
    solution_description: str
    keywords: list
    confidence: float


class SolutionExtractorService:
    """Сервис извлечения решений из тикетов с использованием LLM."""

    def __init__(self, llm_provider: str):
        """Инициализация сервиса извлечения.
        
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
    #             logger.info("OpenAI client initialized for extraction")
    #         except ImportError:
    #             logger.error("openai package not installed")
    #             raise
    #     else:
    #         logger.warning(f"LLM provider '{self.llm_provider}' not fully supported")

    async def extract(self, ticket_text: str) -> Optional[ExtractedSolution]:
        """Извлечь решение из текста тикета.
        
        Аргументы:
            ticket_text: Содержимое тикета
            
        Возвращает:
            ExtractedSolution или None, если извлечение не удалось
        """
        try:
            prompt = self._build_extraction_prompt(ticket_text)
            response = self._client.chat.completions.create(
                model=config.LLM_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=config.LLM_TEMPERATURE,
                max_tokens=1500,
                response_format={"type": "json_object"}
            )

            result_text = response.choices[0].message.content
            result = json.loads(result_text)

            solution = ExtractedSolution(
                problem_description=result.get("problem_description", ""),
                solution_description=result.get("solution_description", ""),
                keywords=result.get("keywords", []),
                confidence=float(result.get("confidence", 0.0))
            )

            logger.info(f"Extracted solution with confidence {solution.confidence}")
            return solution

        except Exception as e:
            logger.error(f"Error extracting solution: {e}")
            return None

    def _build_extraction_prompt(self, ticket_text: str) -> str:
        """Построить подсказку для извлечения решения для LLM.
        
        Аргументы:
            ticket_text: Текст тикета
            
        Возвращает:
            Строка-подсказка
        """
        return f"""Extract the problem and solution from this support ticket.

Ticket:
{ticket_text}

Respond in JSON format:
{{
    "problem_description": "<clear description of the problem>",
    "solution_description": "<step-by-step solution>",
    "keywords": ["<keyword1>", "<keyword2>", ...],
    "confidence": <0.0-1.0>
}}

If no clear solution is present, set confidence to low (0.0-0.3).
You must respond only with valid JSON, no other text."""
