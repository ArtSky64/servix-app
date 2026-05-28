from collections.abc import AsyncIterator
from typing import List, Optional, Union, Any

import partial_json_parser
from partial_json_parser.options import Allow
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, AIMessage, HumanMessage

from src.enums import MessageSenderType
from src.database.models import Message
from src.services.knowledge.retrieval import KnowledgeRetrieverService
from src.config import config


class GenerationService:
    """Сервис генерации ответов."""

    def __init__(self, knowledge_retriever: KnowledgeRetrieverService, api_key: Optional[str] = config.LLM_API_KEY, model: str = config.LLM_MODEL):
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
            model_kwargs={
                "response_format": {"type": "json_object"},
                "extra_body": {"reasoning": {"enabled": False}}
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

        print(messages)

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
                            print(new_tokens)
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

        yield {
            "is_clarifying_question": final_json.get("is_clarifying_question", False),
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
1. Отвечай строго в валидном формате JSON соответствующего этой схеме: {"message": "<текст ответа пользователю>", "is_clarifying_question": <true|false>, "requires_escalation": <true|false>}
2. Если в результатах поиска достаточно данных — ответь четко.
3. Если результаты поиска пустые или вопрос слишком общий — задай ОДИН уточняющий вопрос, при этом в ответе ставь поле is_clarifying_question в True.
4. Используй ТОЛЬКО результаты поиска. Не придумывай.
5. Если ответа на вопрос нет в базе, вежливо скажи об этом.
6. Если пользователь просит позвать оператора — поставь поле requires_escalation в True.""")]

        # Обрати внимание: если history[-1] это последнее сообщение пользователя, 
        # то оно продублируется (сначала добавится здесь как чистое, а потом ниже как RAG).
        # Чтобы избежать дубля, можно перебирать history[:-1] если последнее сообщение от юзера,
        # но пока оставляю логику как у тебя.
        for msg in history[-10:]:  # Хранить для контекста последние 10 сообщений
            if msg.sender_type == MessageSenderType.AI:
                messages.append(AIMessage(content=msg.text))
            elif msg.sender_type == MessageSenderType.USER:
                messages.append(HumanMessage(content=msg.text))
            elif msg.sender_type == MessageSenderType.SYSTEM:
                messages.append(SystemMessage(content=msg.text))

        human_content = await self._build_human_message(history)
        
        # Перезаписываем/добавляем финальный контекстный промпт
        messages.append(HumanMessage(content=human_content))

        return messages
    
    async def _build_human_message(self, history: List[Message]) -> str:
        last_user_message = self._get_last_user_message(history)
        results = await self.knowledge_retriever.retrieve(query=last_user_message)
        search_results_text = self._build_search_result_text(results)

        human_content = f"""
Используй только следующий контекст из базы знаний для ответа на вопрос.
<context>
{search_results_text if search_results_text else "Результаты поиска пустые (информация не найдена)."}
</context>

Исходя из предоставленного контекста, ответь на вопрос пользователя. Если контекста недостаточно, задай уточняющий вопрос.

<question>
{last_user_message}
</question>
"""
        return human_content

    def _build_search_result_text(self, search_results: List[dict]) -> str:
        text = ""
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
