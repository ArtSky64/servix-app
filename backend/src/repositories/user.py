from uuid import UUID
from typing import Optional

from src.database.models import User


class UserRepository:
    async def create_user(self) -> UUID:
        user = await User.create()
        return user.id

    async def get_user(self, user_id: UUID) -> Optional[User]:
        return await User.get_or_none(id=user_id)
