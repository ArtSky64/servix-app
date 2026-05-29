from datetime import datetime
from uuid import UUID
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict

from src.repositories.department import DepartmentRepository
from src.enums import TicketStatus
from src.dependencies import (
    get_current_user,
    get_department_repository
)


router = APIRouter(prefix="/api/v1/departments", tags=["Departments"])

class DepartmentResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    name: str
    created_at: datetime


@router.get("", response_model=List[DepartmentResponseSchema])
async def list_tickets(
    current_user: dict = Depends(get_current_user),
    department_repository: DepartmentRepository = Depends(get_department_repository)
):
    if current_user["role"] == "operator":
        return await department_repository.get_all()
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN)
