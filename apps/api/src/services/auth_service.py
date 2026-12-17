from racemind_schemas import UserCreate
from sqlalchemy.orm import Session

from src.core.exceptions import ConflictError, UnauthorizedError
from src.core.security import get_password_hash, verify_password
from src.models.user import User
from src.repositories.core import user_repo


def authenticate_user(db: Session, email: str, password: str) -> User:
    user = user_repo.get_by_email(db, email=email)
    if not user:
        raise UnauthorizedError("Incorrect email or password")
    if not verify_password(password, user.hashed_password):
        raise UnauthorizedError("Incorrect email or password")
    return user

def register_user(db: Session, user_in: UserCreate) -> User:
    existing_user = user_repo.get_by_email(db, email=user_in.email)
    if existing_user:
        raise ConflictError("Email already registered")
    
    hashed_password = get_password_hash(user_in.password)
    # Using the repository generic create method would expect UserCreate object,
    # but we need to supply the hashed_password instead of plain password.
    # We will build a raw dict and pass to model directly.
    db_obj = User(
        email=user_in.email,
        hashed_password=hashed_password,
        full_name=user_in.full_name,
        is_active=True,
        is_superuser=False
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    return db_obj
