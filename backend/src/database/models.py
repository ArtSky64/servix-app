from tortoise import fields, models

from src.enums import TicketStatus, MessageSenderType


class User(models.Model):
    id = fields.UUIDField(pk=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta: # type: ignore
        table = "users"


class Department(models.Model):
    id = fields.UUIDField(pk=True)
    name = fields.CharField(max_length=255)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta: # type: ignore
        table = "departments"


class Operator(models.Model):
    id = fields.UUIDField(pk=True)
    login = fields.CharField(max_length=100, unique=True)
    password_hash = fields.CharField(max_length=255)
    department = fields.ForeignKeyField(
        "models.Department", 
        related_name="operators", 
        on_delete=fields.CASCADE
    )
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta: # type: ignore
        table = "operators"


class ChatInstance(models.Model):
    id = fields.UUIDField(pk=True)
    user = fields.ForeignKeyField(
        "models.User", 
        related_name="chat_instances", 
        on_delete=fields.CASCADE
    )
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta: # type: ignore
        table = "chat_instances"


class Ticket(models.Model):
    id = fields.UUIDField(pk=True)
    user = fields.ForeignKeyField(
        "models.User", 
        related_name="tickets", 
        on_delete=fields.CASCADE
    )
    chat_instance = fields.ForeignKeyField(
        "models.ChatInstance", 
        related_name="ticket", 
        on_delete=fields.CASCADE
    )
    operator = fields.ForeignKeyField(
        "models.Operator", 
        related_name="tickets", 
        null=True, 
        on_delete=fields.SET_NULL
    )
    status = fields.CharEnumField(TicketStatus, default=TicketStatus.AI_ACTIVE)
    rating = fields.IntField(null=True)
    department = fields.ForeignKeyField(
        "models.Department", 
        related_name="tickets", 
        null=True, 
        on_delete=fields.SET_NULL
    )
    summary = fields.TextField(null=True)
    priority = fields.IntField(null=True)
    note = fields.TextField(null=True)
    updated_at = fields.DatetimeField(auto_now=True) # TODO

    class Meta: # type: ignore
        table = "tickets"


class Message(models.Model):
    id = fields.UUIDField(pk=True)
    chat_instance = fields.ForeignKeyField(
        "models.ChatInstance", 
        related_name="messages", 
        on_delete=fields.CASCADE
    )
    sender_id = fields.UUIDField() # 
    sender_type = fields.CharEnumField(MessageSenderType)
    text = fields.TextField()
    metadata = fields.JSONField(null=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta: # type: ignore
        table = "messages"


class KnowledgeArticle(models.Model):
    """Статья знаний из разных источников (Confluence, тикеты и т.п.)"""
    id = fields.UUIDField(pk=True)
    title = fields.CharField(max_length=500, null=True)
    content = fields.TextField()
    source_type = fields.CharField(max_length=50)  # 'confluence', 'ticket', 'manual'
    source_id = fields.CharField(max_length=255, null=True)  # Внешний ID
    external_url = fields.CharField(max_length=2048, null=True)
    metadata = fields.JSONField(default={})
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta: # type: ignore
        table = "knowledge_articles"


class KnowledgeChunk(models.Model):
    """Обработанные чанки статей знаний для эмбеддинга и поиска"""
    id = fields.UUIDField(pk=True)
    article = fields.ForeignKeyField(
        "models.KnowledgeArticle",
        related_name="chunks",
        on_delete=fields.CASCADE
    )
    chunk_text = fields.TextField()
    chunk_index = fields.IntField()  # Позиция чанка внутри статьи
    token_count = fields.IntField(null=True)
    metadata = fields.JSONField(default={})
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta: # type: ignore
        table = "knowledge_chunks"


class KnowledgeEmbedding(models.Model):
    """Векторные эмбеддинги для чанков знаний"""
    id = fields.UUIDField(pk=True)
    chunk = fields.ForeignKeyField(
        "models.KnowledgeChunk",
        related_name="embeddings",
        on_delete=fields.CASCADE
    )
    vector = fields.JSONField()  # Хранить как JSON-массив
    embedding_model = fields.CharField(max_length=255)  # Название/версия модели
    embedding_model_version = fields.CharField(max_length=50, null=True)
    qdrant_point_id = fields.BigIntField(null=True)  # Ссылка на ID точки в Qdrant
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta: # type: ignore
        table = "knowledge_embeddings"