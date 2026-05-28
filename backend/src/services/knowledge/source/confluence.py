from typing import List, Optional

from atlassian import Confluence

from src.services.knowledge.source.base import KnowledgeSource
from src.config import config
from src.services.models import KnowledgeDocument


class ConfluenceKnowledgeSource(KnowledgeSource):
    """Получает статьи знаний из Confluence."""
    SOURCE_TYPE = "confluence"

    def __init__(
        self,
        url: Optional[str] = config.CONFLUENCE_URL,
        username: Optional[str] = config.CONFLUENCE_USERNAME,
        api_token: Optional[str] = config.CONFLUENCE_API_TOKEN,
        space: Optional[str] = config.CONFLUENCE_SPACE
    ):
        """Инициализация источника Confluence.
        
        Аргументы:
            url: URL сервера Confluence
            username: Имя пользователя для авторизации
            api_token: API токен для аутентификации
            space: Ключ пространства Confluence для выборки
        """
        if not url:
            raise ValueError("Confluence URL is required")
        if not username:
            raise ValueError("Confluence username is required")
        if not api_token:
            raise ValueError("Confluence API token is required")
        if not space:
            raise ValueError("Confluence space is required")

        self.url = url
        self.username = username
        self.api_token = api_token
        self.space = space
        
        self._client = Confluence(
            url=self.url,
            username=self.username,
            password=self.api_token
        )

    async def fetch(self) -> List[KnowledgeDocument]:
        documents = []

        pages = self._client.get_all_pages_from_space(self.space, expand="body.storage")
        
        for page in pages:
            documents.append(KnowledgeDocument(
                title=page['title'],
                content=page['body']['storage']['value'],
                source_type=self.SOURCE_TYPE
            ))

        return documents
