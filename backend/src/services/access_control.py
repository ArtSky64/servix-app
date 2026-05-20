from uuid import UUID

from src.enums import TicketStatus
from src.repositories import TicketRepository, OperatorRepository

class AccessControlService:
    def __init__(
            self, 
            ticket_repository: TicketRepository,
            operator_repository: OperatorRepository
        ):
        self.ticket_repository = ticket_repository
        self.operator_repository = operator_repository

    def assert_is_operator(self, user_role: str) -> None:
        if user_role != "operator":
            raise PermissionError("Требуется роль оператора")
        
    def assert_is_user(self, user_role: str) -> None:
        if user_role != "user":
            raise PermissionError("Требуется роль пользователя")

    async def assert_can_write_ticket(self, user_id: UUID, user_role: str, ticket_id: UUID) -> None:
        ticket = await self.ticket_repository.get_ticket(ticket_id)
        if not ticket:
            raise ValueError("Тикет не найден")
        
        if ticket.status == TicketStatus.CLOSED:
            raise PermissionError("Этот тикет уже закрыт")

        if user_role == "operator":
            if not ticket.operator_id: # type: ignore
                raise PermissionError("Этот тикет еще не взят в работу")
            elif ticket.operator_id != user_id: # type: ignore
                raise PermissionError("Этот тикет уже обрабатывается другим оператором")
        else:
            if ticket.user_id != user_id: # type: ignore
                raise PermissionError("У вас нет доступа к этому тикету")
            
    async def assert_can_read_ticket(self, user_id: UUID, user_role: str, ticket_id: UUID) -> None:
        ticket = await self.ticket_repository.get_ticket(ticket_id)
        if not ticket:
            raise ValueError("Тикет не найден")

        if user_role != "operator":
            if ticket.user_id != user_id: # type: ignore
                raise PermissionError("У вас нет доступа к этому тикету")
            
    async def assert_can_rate_ticket(self, user_id: UUID, user_role: str, ticket_id: UUID) -> None:
        if user_role != "user":
            raise PermissionError("Требуется роль пользователя")
        
        ticket = await self.ticket_repository.get_ticket(ticket_id)
        if not ticket:
            raise ValueError("Тикет не найден")

        if ticket.user_id != user_id: # type: ignore
            raise PermissionError("У вас нет доступа к этому тикету")
            
    async def assert_can_claim_ticket(self, user_id: UUID, user_role: str, ticket_id: UUID, department_id: UUID) -> None:
        pass # TODO
        
    async def assert_can_access_department(self, user_id: UUID, user_role: str, department_id: UUID) -> None:
        self.assert_is_operator(user_role)

        is_assigned = await self.operator_repository.is_operator_assigned_to_department(
            operator_id=user_id, 
            department_id=department_id
        )

        if not is_assigned:
            raise PermissionError(f"Оператор {user_id} не назначен на отдел {department_id}")
