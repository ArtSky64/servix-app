from collections.abc import AsyncIterator
from typing import List, Optional, Union, Any
import logging

import partial_json_parser
from partial_json_parser.options import Allow
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, AIMessage, HumanMessage

from src.enums import MessageSenderType
from src.database.models import Message
from src.services.knowledge.retrieval import KnowledgeRetrieverService
from src.config import config


logger = logging.getLogger(__name__)

class GenerationService:
    """Сервис генерации ответов."""

    def __init__(self, knowledge_retriever: KnowledgeRetrieverService, api_key: Optional[str] = config.LLM_API_KEY, model: str = config.LLM_MODEL, llm_temperature: float = config.LLM_TEMPERATURE):
        """Инициализация сервиса генерации.

        Аргументы:
            knowledge_retriever: Cервис поиска знаний для RAG
        """
        if not api_key:
            raise ValueError("LLM_API_KEY is not set")

        self.knowledge_retriever = knowledge_retriever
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

    async def stream_answer(
        self,
        history: List[Message],
    ) -> AsyncIterator[Union[str, dict[str, Any]]]:
        """Сгенерировать ответ.

        Аргументы:
            history: История чата

        Возвращает (Yield):
            Фрагменты текста ответа (str), а последним элементом итоговый словарь (dict) со всеми полями.
        """
        messages = await self._build_messages(history)

        stream = self._client.astream(messages)

        accumulated_text = ""
        last_visible_text = ""

        async for chunk in stream:
            if not chunk.content:
                continue
                
            accumulated_text += str(chunk.content)
            
            try:
                result = partial_json_parser.loads(accumulated_text, Allow.ALL)
                
                if isinstance(result, dict) and "message" in result:
                    current_text = result["message"]
                    if isinstance(current_text, str):
                        new_tokens = current_text[len(last_visible_text):]
                        if new_tokens:
                            yield new_tokens
                            last_visible_text = current_text
                            
            except (ValueError, SyntaxError, Exception):
                continue

        try:
            final_json = partial_json_parser.loads(accumulated_text, Allow.ALL)
            if not isinstance(final_json, dict):
                final_json = {}
        except Exception:
            final_json = {}
        logger.info(f"Final JSON: {final_json}")
        yield {
            "problem_solved": final_json.get("problem_solved", False),
            "requires_escalation": final_json.get("requires_escalation", False),
            "full_message": final_json.get("message", last_visible_text)
        }

    async def _build_messages(self, history: List[Message]) -> List[Union[SystemMessage, HumanMessage, AIMessage]]:
        """Построить список сообщений для API LLM.

        Аргументы:
            history: История сообщений чата

        Возвращает:
            Список словарей сообщений для OpenAI API
        """
        messages: List[Union[SystemMessage, HumanMessage, AIMessage]] = [
            SystemMessage(content="""Ты — профессиональный саппорт-бот. 
У тебя есть доступ к результатам поиска из базы знаний и истории диалога.
ПРАВИЛА:
1. Отвечай строго в валидном формате JSON соответствующего этой схеме: {"message": "<текст ответа пользователю>", "problem_solved": <true|false>, "requires_escalation": <true|false>}
2. Если в результатах поиска достаточно данных — ответь четко.
3. Используй ТОЛЬКО результаты поиска. Не придумывай.
4. Если ты считаешь что вопрос пользователя решен то поставь поле problem_solved в True.
5. Если результаты поиска пустые и вопрос слишком общий — задай один уточняющий вопрос.
7. Если ответа на вопрос нет в базе, вежливо скажи об этом и скажи что позвал оператора, поставь поле requires_escalation в True.
8. Если пользователь просит позвать оператора — поставь поле requires_escalation в True и скажи пользователю что оператор скоро подключится.""")]

        for msg in history[-10:]:  # Хранить для контекста последние 10 сообщений
            if msg.sender_type == MessageSenderType.AI:
                messages.append(AIMessage(content=msg.text))
            elif msg.sender_type == MessageSenderType.USER:
                messages.append(HumanMessage(content=msg.text))
            elif msg.sender_type == MessageSenderType.SYSTEM:
                messages.append(SystemMessage(content=msg.text))

        human_content = await self._build_human_message(history)
        
        messages.append(HumanMessage(content=human_content))

        print(messages)

        return messages
    
    async def _build_human_message(self, history: List[Message]) -> str:
        last_user_message = self._get_last_user_message(history)
        results = await self.knowledge_retriever.retrieve(query=last_user_message)
        search_results_text = self._build_search_result_text(results)

        human_content = f"""
Используй только следующий контекст из базы знаний для ответа на вопрос.
<context>
{search_results_text}
</context>

Исходя из предоставленного контекста, ответь на вопрос пользователя. Если контекста недостаточно, задай уточняющий вопрос.

<question>
{last_user_message}
</question>
"""
        return human_content

    def _build_search_result_text(self, search_results: List[dict]) -> str:
        text = ""
        if len(search_results) == 0:
            return "Результаты поиска пустые (информация не найдена)."
        else:
            if search_results[0]['score'] < 0.7:
                logger.info("Получены малорелевантные результаты поиска.")
                return "Получены малорелевантные результаты поиска."
            for i, result in enumerate(search_results):
                text += f"[{i + 1}] Информация из базы знаний: {result.get('text', '')}\n"
        
        return text

    def _get_last_user_message(self, history: List[Message]) -> str:
        """Получить последнее сообщение пользователя из истории.
        
        Аргументы:
            history: История чата
            
        Возвращает:
            Текст последнего сообщения пользователя или пустую строку
        """
        for msg in reversed(history):
            if msg.sender_type == MessageSenderType.USER or msg.sender_type.value == "user":
                return msg.text
        return ""
