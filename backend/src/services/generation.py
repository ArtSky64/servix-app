import asyncio
from collections.abc import AsyncIterator
from src.database.models import Message # TODO создать отдельную DTO 
from typing import List


class GenerationService:
    async def stream_answer(self, history: List[Message]) -> AsyncIterator[str]:
        """Test"""
        mock_text = (
            "Эта проблема обычно решается так\n" \
            "1. Первый шаг решения\n" \
            "2. Второй шаг решения\n" \
            "3. Третий шаг решения\n" \
            "Рад был помочь!"
        )

        chunks = mock_text.split(" ")

        for i, chunk in enumerate(chunks):
            current_chunk = chunk + (" " if i < len(chunks) - 1 else "")
            
            yield current_chunk
            
            await asyncio.sleep(0.1)
