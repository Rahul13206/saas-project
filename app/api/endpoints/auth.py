from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Body
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from jose import jwt, JWTError

from app.core.database import get_db
from app.core import security
from app.core.config import settings
from app.models.user import User
from app.schemas.user import UserCreate, User as UserSchema
from app.schemas.token import Token, TokenPayload
from app.services import user_service
from app.api import deps
from app.tasks.email_tasks import send_welcome_email, send_verification_email, send_password_reset_email
from app.core.redis_client import redis_client
from pydantic import BaseModel, EmailStr, validator

router = APIRouter()

@router.post("/register", response_model=UserSchema, status_code=status.HTTP_201_CREATED)
def register(*, db: Session = Depends(get_db), user_in: UserCreate):
    """
    Register a new user.
    """
    user = user_service.get_user_by_email(db, email=user_in.email)
    if user:
        raise HTTPException(
            status_code=400,
            detail="The user with this username already exists in the system.",
        )
    user = user_service.create_user(db, user_in=user_in)
    
    # Send verification email asynchronously via Celery
    verify_token = security.create_email_verification_token(email=user.email)
    
    send_welcome_email.delay(user_email=user.email, full_name=user.full_name)
    send_verification_email.delay(
        user_email=user.email, 
        full_name=user.full_name, 
        verification_token=verify_token
    )
    
    return user

@router.post("/login", response_model=Token, status_code=status.HTTP_200_OK)
def login(*, db: Session = Depends(get_db), form_data: OAuth2PasswordRequestForm = Depends()):
    """
    OAuth2 compatible token login, get an access token for future requests.
    """
    user = user_service.get_user_by_email(db, email=form_data.username)
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect email or password")
        
    if user.is_locked:
        raise HTTPException(status_code=403, detail="Account is locked due to too many failed attempts")
        
    if not security.verify_password(form_data.password, user.hashed_password):
        user.failed_login_attempts += 1
        if user.failed_login_attempts >= 5:
            user.is_locked = True
        db.commit()
        if user.is_locked:
            raise HTTPException(status_code=403, detail="Account has been locked due to 5 failed attempts")
        raise HTTPException(status_code=400, detail="Incorrect email or password")
        
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
        
    # Reset failed attempts
    user.failed_login_attempts = 0
    db.commit()
        
    access_token = security.create_access_token(subject=user.id)
    refresh_token = security.create_refresh_token(subject=user.id)
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
    }

@router.post("/verify-email", response_model=dict, status_code=status.HTTP_200_OK)
def verify_email(*, db: Session = Depends(get_db), token: str):
    """
    Verify user's email using token.
    """
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
        )
        token_data = TokenPayload(**payload)
        if token_data.type != "email_verification":
            raise HTTPException(status_code=400, detail="Invalid token type")
    except JWTError:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
        
    user = user_service.get_user_by_email(db, email=token_data.sub)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    if user.is_verified:
        return {"msg": "Email already verified"}
        
    user_service.verify_user_email(db, user=user)
    return {"msg": "Email successfully verified"}

@router.post("/refresh-token", response_model=Token, status_code=status.HTTP_200_OK)
def refresh_token(*, db: Session = Depends(get_db), refresh_token: str = Body(..., embed=True)):
    """
    Refresh access token.
    """
    try:
        payload = jwt.decode(
            refresh_token, settings.SECRET_KEY, algorithms=[security.ALGORITHM]
        )
        token_data = TokenPayload(**payload)
        if token_data.type != "refresh":
            raise HTTPException(status_code=400, detail="Invalid token type")
    except JWTError:
        raise HTTPException(status_code=403, detail="Invalid or expired token")
        
    import uuid
    user = db.query(User).filter(User.id == uuid.UUID(token_data.sub)).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=404, detail="User not found or inactive")
        
    new_access_token = security.create_access_token(subject=user.id)
    new_refresh_token = security.create_refresh_token(subject=user.id)
    
    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
    }

@router.post("/logout", response_model=dict, status_code=status.HTTP_200_OK)
def logout(token: str = Depends(deps.oauth2_scheme)):
    """
    Logout route
    """
    try:
        # Decode to get expiry and type
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[security.ALGORITHM], options={"verify_exp": False})
        expire = payload.get("exp")
        if expire:
            import time
            ttl = expire - int(time.time())
            if ttl > 0:
                redis_client.setex(f"bl_{token}", ttl, "blacklisted")
    except JWTError:
        pass # If we can't parse it, ignore
        
    return {"msg": "Successfully logged out. Token has been blacklisted."}

@router.get("/me", response_model=UserSchema, status_code=status.HTTP_200_OK)
def read_current_user(current_user: User = Depends(deps.get_current_active_user)):
    """
    Get current user.
    """
    return current_user

class ForgotPassword(BaseModel):
    email: EmailStr

class ResetPassword(BaseModel):
    token: str
    new_password: str
    
    @validator("new_password")
    def validate_password(cls, v):
        import re
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must have at least one uppercase letter")
        if not re.search(r"\d", v):
            raise ValueError("Password must have at least one number")
        if not re.search(r"[@$!%*?&#^()_+\-=\[\]{};':\"\\|,.<>\/?]", v):
            raise ValueError("Password must have at least one special character")
        return v

@router.post("/forgot-password", response_model=dict)
def forgot_password(data: ForgotPassword, db: Session = Depends(get_db)):
    user = user_service.get_user_by_email(db, email=data.email)
    if user:
        reset_token = security.create_access_token(subject=user.id, expires_delta=timedelta(hours=1))
        # Note: changing type to password_reset
        from jose import jwt
        payload = jwt.decode(reset_token, settings.SECRET_KEY, algorithms=["HS256"], options={"verify_exp": False})
        payload["type"] = "password_reset"
        reset_token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
        
        send_password_reset_email.delay(user_email=user.email, full_name=user.full_name, token=reset_token)
    return {"msg": "If an account exists, a reset link was sent."}

@router.post("/reset-password", response_model=dict)
def reset_password(data: ResetPassword, db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(data.token, settings.SECRET_KEY, algorithms=[security.ALGORITHM])
        if payload.get("type") != "password_reset":
            raise HTTPException(status_code=400, detail="Invalid token type")
        user_id = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
        
    import uuid
    user = db.query(User).filter(User.id == uuid.UUID(user_id)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    user.hashed_password = security.get_password_hash(data.new_password)
    user.is_locked = False
    user.failed_login_attempts = 0
    db.commit()
    return {"msg": "Password updated successfully."}
