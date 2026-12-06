import os
from typing import Annotated, Literal

from dotenv import load_dotenv
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, EmailStr, StringConstraints
from sqlalchemy.orm import Session

from Schemas import Failure, Success
from database import get_db
from models import User
from security import check_password, create_token, decode_token, hash_password

load_dotenv()

COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"

router = APIRouter(
    prefix="/api/v1/auth",
    responses={400: {"model": Failure}, 401: {"model": Failure}},
)

bearer_scheme = HTTPBearer(auto_error=False)

# input validation rules
UsernameStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=50)]
PasswordStr = Annotated[str, StringConstraints(min_length=6, max_length=100)]


class RegisterInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: UsernameStr
    email: EmailStr
    password: PasswordStr
    role: Literal["researcher", "admin"] = "researcher"


class LoginInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str
    password: str


class ChangePasswordInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    old_password: str
    new_password: PasswordStr


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# signup endpoint for new users
@router.post("/register", status_code=201, response_model=Success[UserOut])
def register_user(payload: RegisterInput, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(
        (User.username == payload.username) | (User.email == payload.email)
    ).first()
    if existing_user:
        raise HTTPException(400, "Username or email already registered")

    new_user = User(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return Success(data=UserOut(
        id=new_user.id,
        username=new_user.username,
        email=new_user.email,
        role=new_user.role,
    ))


# login endpoint setting HttpOnly cookie + returning user info
@router.post("/login", response_model=Success[TokenOut])
def login_user(payload: LoginInput, response: Response, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not check_password(payload.password, user.password_hash):
        raise HTTPException(401, "Invalid username or password")

    token = create_token(user.id, user.role)
    response.set_cookie(
        key="token",
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="strict",
        max_age=1800,
    )
    return Success(data=TokenOut(
        access_token=token,
        user=UserOut(id=user.id, username=user.username, email=user.email, role=user.role),
    ))


# dependency to read jwt from HttpOnly cookie (or Bearer header fallback)
def get_current_user(
    token: str | None = Cookie(default=None),
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    raw_token = token or (creds.credentials if creds else None)
    if not raw_token:
        raise HTTPException(401, "Not authenticated")

    data = decode_token(raw_token)
    if not data or "sub" not in data:
        raise HTTPException(401, "Invalid or expired token")

    user = db.get(User, int(data["sub"]))
    if not user:
        raise HTTPException(401, "User not found")
    return user


# current logged-in user and role
@router.get("/me", response_model=Success[UserOut])
def get_me(user: User = Depends(get_current_user)):
    return Success(data=UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role,
    ))


# logout endpoint clearing cookie
@router.post("/logout", response_model=Success[dict[str, str]])
def logout_user(response: Response):
    response.delete_cookie(key="token", httponly=True, secure=COOKIE_SECURE, samesite="strict")
    return Success(data={"message": "Logged out successfully"})


# change password for logged-in user
@router.post("/change-password", response_model=Success[dict[str, str]])
def change_password(
    payload: ChangePasswordInput,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not check_password(payload.old_password, user.password_hash):
        raise HTTPException(400, "Old password is incorrect")

    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return Success(data={"message": "Password updated successfully"})