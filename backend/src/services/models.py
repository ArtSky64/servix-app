from pydantic import BaseModel

class MessageDTO(BaseModel):
    pass  # TODO: определить поля DTO


class KnowledgeDocument(BaseModel):
    title: str
    content: str
    source_type: str
