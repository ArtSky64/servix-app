from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr

from src.repositories import UserRepository, OperatorRepository
from src.services.auth import AuthService
from src.dependencies import get_auth_service, get_user_repository, get_operator_repository


router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

class OperatorLoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"



@router.post("/guest/login", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def auth_guest(
    auth_service: AuthService = Depends(get_auth_service),
    user_repository: UserRepository = Depends(get_user_repository)
):
    user_id = await user_repository.create_user()
    
    token = auth_service.create_token(user_id=user_id, user_type="user")
    
    return TokenResponse(access_token=token)


@router.post("/operator/login", response_model=TokenResponse)
async def login_operator(
    body: OperatorLoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
    operator_repository: OperatorRepository = Depends(get_operator_repository)
):
    operator = await operator_repository.get_by_email(body.email)
    
    if not operator or not auth_service.verify_password(body.password, operator.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль"
        )
    
    token = auth_service.create_token(user_id=operator.id, user_type="operator")
    
    return TokenResponse(access_token=token)
