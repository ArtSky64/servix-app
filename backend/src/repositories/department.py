from uuid import UUID
from typing import List, Optional, cast

from src.database.models import Department

class DepartmentRepository:
    async def create_department(self, name: str) -> Department:
        department = await Department.create(name=name)
        return department

    async def get_by_name(self, name: str) -> Optional[Department]:
        return await Department.get_or_none(name=name)

    async def get_by_id(self, department_id: UUID) -> Optional[Department]:
        return await Department.get_or_none(id=department_id)
    
    async def get_all_names(self) -> list[str]:
        raw_data = await Department.all().values_list("name", flat=True)
        return cast(List[str], raw_data)
    
    async def get_all(self) -> list[Department]:
        return await Department.all()
