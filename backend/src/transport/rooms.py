from uuid import UUID


class ChatRooms:
    @classmethod
    def ticket(cls, ticket_id: UUID) -> str:
        return f"ticket:{ticket_id}"
    
    @classmethod
    def department(cls, department_id: UUID) -> str:
        return f"department:{department_id}"
    