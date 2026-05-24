"""Источник знаний из Confluence."""

import logging
from typing import List, Optional

from src.services.knowledge.source.base import KnowledgeSource, KnowledgeSourceArticle
from src.config import config


logger = logging.getLogger(__name__)


class ConfluenceKnowledgeSource(KnowledgeSource):
    """Получает статьи знаний из Confluence."""

    def __init__(
        self,
        url: str = config.CONFLUENCE_URL,
        username: str = config.CONFLUENCE_USERNAME,
        api_token: str = config.CONFLUENCE_API_TOKEN,
        spaces: Optional[List[str]] = None
    ):
        """Инициализация источника Confluence.
        
        Аргументы:
            url: URL сервера Confluence
            username: Имя пользователя для авторизации
            api_token: API токен для аутентификации
            spaces: Список ключей пространств Confluence для выборки (если None — все)
        """
        self.url = url
        self.username = username
        self.api_token = api_token
        self.spaces = spaces or []
        self._client = None
        self._initialize_client()

    def _initialize_client(self) -> None:
        """Инициализация клиента Confluence API."""
        if not self.url or not self.username or not self.api_token:
            logger.warning("Confluence credentials not provided, source will not work")
            return

        try:
            from atlassian import Confluence
            self._client = Confluence(
                url=self.url,
                username=self.username,
                password=self.api_token
            )
            logger.info("Confluence client initialized successfully")
        except ImportError:
            logger.error("atlassian-python-api package not installed")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Confluence client: {e}")
            raise

    async def fetch(self) -> List[KnowledgeSourceArticle]:
        """Получить страницы из Confluence.
        
        Возвращает:
            Список объектов KnowledgeSourceArticle
        """
        if not self._client:
            logger.warning("Confluence client not initialized, returning empty list")
            return []

        articles = []

        try:
            # Если указаны пространства, получить из них; иначе получить все
            spaces_to_fetch = self.spaces if self.spaces else [None]

            for space in spaces_to_fetch:
                pages = self._get_pages_from_space(space)

                for page in pages:
                    try:
                        article = KnowledgeSourceArticle(
                            content=page.get("body", ""),
                            source_type="confluence",
                            source_id=page.get("id"),
                            title=page.get("title"),
                            external_url=page.get("url"),
                            metadata={
                                "space": page.get("space"),
                                "last_modified": page.get("modified")
                            }
                        )
                        articles.append(article)
                    except Exception as e:
                        logger.warning(f"Failed to process Confluence page {page.get('id')}: {e}")
                        continue

            logger.info(f"Fetched {len(articles)} articles from Confluence")
            return articles

        except Exception as e:
            logger.error(f"Error fetching from Confluence: {e}")
            raise

    def _get_pages_from_space(self, space_key: Optional[str] = None) -> List[dict]:
        """Получить страницы из пространства Confluence.
        
        Аргументы:
            space_key: Ключ пространства (если None — получить все страницы)
            
        Возвращает:
            Список словарей-страниц
        """
        pages = []

        try:
            if space_key:
                # Получить из конкретного пространства
                cql = f'space = "{space_key}"'
            else:
                # Получить всё содержимое
                cql = 'type = page'

            results = self._client.cql(cql)

            for result in results.get("results", []):
                pages.append({
                    "id": result.get("id"),
                    "title": result.get("title"),
                    "space": result.get("space", {}).get("key"),
                    "body": self._get_page_content(result.get("id")),
                    "url": result.get("_links", {}).get("webui"),
                    "modified": result.get("lastModified")
                })

        except Exception as e:
            logger.warning(f"Error fetching pages from space {space_key}: {e}")

        return pages

    def _get_page_content(self, page_id: str) -> str:
        """Получить полный контент страницы.
        
        Аргументы:
            page_id: ID страницы Confluence
            
        Возвращает:
            Содержимое страницы как строку
        """
        try:
            page = self._client.get_page_by_id(
                page_id,
                expand="body.storage"
            )
            return page.get("body", {}).get("storage", {}).get("value", "")
        except Exception as e:
            logger.warning(f"Failed to get content for page {page_id}: {e}")
            return ""
