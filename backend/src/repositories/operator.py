from uuid import UUID
from typing import Optional

from src.database.models import Operator

class OperatorRepository:
    async def get_operator(self, operator_id: UUID) -> Optional[Operator]:
        return await Operator.get_or_none(id=operator_id).prefetch_related("department")

    async def get_by_email(self, email: str) -> Optional[Operator]:
        return await Operator.get_or_none(login=email).prefetch_related("department")
    
    async def is_operator_assigned_to_department(self, operator_id: UUID, department_id: UUID) -> bool:
        return await Operator.filter(
            id=operator_id, 
            department_id=department_id
        ).exists()