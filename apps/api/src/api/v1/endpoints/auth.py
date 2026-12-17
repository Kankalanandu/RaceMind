from typing import Any

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from racemind_schemas import Token, UserCreate, UserResponse
from sqlalchemy.orm import Session

from src.api import deps
from src.core.rate_limit import rate_limit_login, rate_limit_register
from src.core.security import create_access_token
from src.services import auth_service

router = APIRouter()


@router.post("/login", response_model=Token, dependencies=[Depends(rate_limit_login)])
def login_access_token(
    db: Session = Depends(deps.get_db),
    form_data: OAuth2PasswordRequestForm = Depends()
) -> Any:
    """OAuth2 compatible token login, get an access token for future requests."""
    user = auth_service.authenticate_user(db, email=form_data.username, password=form_data.password)
    access_token = create_access_token(subject=user.email)
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/register", response_model=UserResponse, dependencies=[Depends(rate_limit_register)])
def register(
    user_in: UserCreate,
    db: Session = Depends(deps.get_db)
) -> Any:
    """Register new user."""
    return auth_service.register_user(db, user_in=user_in)
