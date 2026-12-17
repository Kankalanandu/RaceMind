from typing import Generator

import jwt
from fastapi import Depends
from jwt import InvalidTokenError
from pydantic import ValidationError
from racemind_config import settings
from racemind_schemas import TokenData
from sqlalchemy.orm import Session

from src.core.exceptions import UnauthorizedError
from src.core.security import oauth2_scheme
from src.database import SessionLocal
from src.models.user import User
from src.repositories.core import user_repo


def get_db() -> Generator:
    try:
        db = SessionLocal()
        yield db
    finally:
        db.close()

def get_current_user(
    db: Session = Depends(get_db), token: str = Depends(oauth2_scheme)
) -> User:
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
        email: str = payload.get("sub")
        if email is None:
            raise UnauthorizedError("Invalid token payload")
        token_data = TokenData(email=email)
    except (InvalidTokenError, ValidationError):
        raise UnauthorizedError("Could not validate credentials")
    
    user = user_repo.get_by_email(db, email=token_data.email)
    if not user:
        raise UnauthorizedError("User not found")
    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    if not current_user.is_active:
        from src.core.exceptions import ForbiddenError
        raise ForbiddenError("Inactive user")
    return current_user


def get_current_superuser(
    current_user: User = Depends(get_current_active_user),
) -> User:
    if not current_user.is_superuser:
        from src.core.exceptions import ForbiddenError
        raise ForbiddenError("The user does not have administrative privileges")
    return current_user

