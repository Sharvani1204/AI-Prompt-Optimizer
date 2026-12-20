import logging
import re
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException
import database as db
from backend.schemas import (
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    UserProfile,
)
from backend.security import get_current_user

logger = logging.getLogger("PromptOpt.Auth")
router = APIRouter(prefix="/auth", tags=["Authentication"])
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@router.post("/register", response_model=UserProfile)
def register_endpoint(request: RegisterRequest):
    full_name = request.full_name.strip()
    email = request.email.strip().lower()
    if not full_name:
        raise HTTPException(status_code=400, detail="Full name is required.")
    if not EMAIL_PATTERN.match(email):
        raise HTTPException(status_code=400, detail="Please provide a valid email address.")
    if len(request.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters long.")
    try:
        user = db.create_user(full_name=full_name, email=email, password=request.password)
        return UserProfile(**user.to_dict())
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Error in /auth/register: {e}")
        raise HTTPException(status_code=500, detail="Registration failed.")


@router.post("/login", response_model=AuthResponse)
def login_endpoint(request: LoginRequest):
    user = db.authenticate_user(email=request.email, password=request.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    token = db.create_session(user.id)
    return AuthResponse(user=UserProfile(**user.to_dict()), token=token)


@router.post("/logout")
def logout_endpoint(authorization: Optional[str] = Header(default=None)):
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        db.delete_session(token)
    return {"status": "logged_out"}


@router.get("/me", response_model=UserProfile)
def me_endpoint(current_user=Depends(get_current_user)):
    return UserProfile(**current_user.to_dict())


@router.patch("/profile", response_model=UserProfile)
def update_profile_endpoint(
    request: ProfileUpdateRequest,
    current_user=Depends(get_current_user),
):
    clean_name = request.full_name.strip()
    if not clean_name:
        raise HTTPException(status_code=400, detail="Full name cannot be empty.")
    updated = db.update_user_profile(current_user.id, clean_name)
    if updated is None:
        raise HTTPException(status_code=404, detail="User account not found.")
    return UserProfile(**updated.to_dict())


@router.post("/change-password")
def change_password_endpoint(
    request: ChangePasswordRequest,
    current_user=Depends(get_current_user),
):
    if len(request.new_password) < 6:
        raise HTTPException(status_code=400, detail="New password must be at least 6 characters long.")
    ok = db.change_user_password(current_user.id, request.current_password, request.new_password)
    if not ok:
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    return {"status": "password_updated"}
