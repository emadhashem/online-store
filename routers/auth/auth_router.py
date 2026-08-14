from fastapi import APIRouter, HTTPException, Request, status, BackgroundTasks, Response
from .schemas import RefreshTokenResponse, RegisterUser, LoginUser, LoginResponse, UserOut, ForgotPasswordRequest, ResetPasswordRequest
from database.async_config import async_db_dependency
from database.models import Users, PasswordResetToken, RefreshToken
from .auth_helper import PasswordHasher, token_manager_dependency, current_user_dependency
from datetime import timedelta
from sqlalchemy.orm import undefer
from email_utils.email_sender import email_dependency
from sqlalchemy import select, update
from starlette.concurrency import run_in_threadpool
from common.token_utils import TokenUtils
from common.cookies import set_refresh_cookie, clear_refresh_cookie
from datetime import datetime, timezone
from common.rate_limit import limiter


router = APIRouter(
    prefix="/auth",
    tags=["auth"]
)

@router.post("/login", response_model=LoginResponse)
async def login(response: Response,
                db: async_db_dependency,
                user: LoginUser,
                token_manager: token_manager_dependency):
    result = await db.execute(
        select(Users).where(Users.email == user.email).options(undefer(Users.hashed_password))
    )
    found_user = result.scalar_one_or_none()
    if found_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    if not found_user.hashed_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    is_valid = await run_in_threadpool(PasswordHasher.verify_password, user.password, found_user.hashed_password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    raw_refresh_token = TokenUtils.generate_secure_token()
    hashed_refresh_token = TokenUtils.hash_token(raw_refresh_token)
    db.add(RefreshToken(
        user_id=found_user.id,
        token_hash=hashed_refresh_token,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7)  # Example expiration
    ))
    await db.commit()
    set_refresh_cookie(response, raw_refresh_token)
    access_token_expires = timedelta(minutes=token_manager.expire_minutes)
    access_token = token_manager.create_access_token(
        data={"sub": found_user.email, "id" : found_user.id, "role" : found_user.role}, expires_delta=access_token_expires
    )  
    return {"access_token": access_token, "token_type": "bearer", "user": found_user}


@router.post("/register", response_model=UserOut)
async def register(
    db: async_db_dependency,
    email_sender : email_dependency,
    payload: RegisterUser,
    background_tasks: BackgroundTasks
    ):
    result = await db.execute(
        select(Users).where(Users.email == payload.email)
    )
    found_user = result.scalar_one_or_none()
    if found_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    hashed_password = await run_in_threadpool(PasswordHasher.hash_password, payload.password)
    new_user = Users(
        email=payload.email,
        hashed_password=hashed_password,
        role=payload.role,
    )
    db.add(new_user)
    await db.commit()
    background_tasks.add_task(email_sender.send_verification_email, to=payload.email, token="dummy_token_for_now")
    await db.refresh(new_user)
    return new_user


@router.post("/forgot-password")
@limiter.limit("3/hour")
async def forgot_password(request: Request,
                        payload: ForgotPasswordRequest,
                        db: async_db_dependency,
                        email_sender: email_dependency,
                        background_tasks: BackgroundTasks):
    result = await db.execute(
        select(Users).where(Users.email == payload.email)
    )
    found_user = result.scalar_one_or_none()
    if found_user is not None:
        # invalidate any existing tokens for this user
        await db.execute(
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == found_user.id,
                PasswordResetToken.used_at.is_(None)
            )
            .values(used_at=datetime.now(timezone.utc))
        )

        raw_token = TokenUtils.generate_secure_token()
        hashed_token = TokenUtils.hash_token(raw_token)
        reset_token = PasswordResetToken(
            user_id=found_user.id,
            token_hash=hashed_token,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=15)
        )
        db.add(reset_token)
        await db.commit()
        background_tasks.add_task(email_sender.send_password_reset_email, to=found_user.email, token=raw_token)
    return {"message": "If the email exists, a password reset link has been sent."}


    

@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest, db: async_db_dependency):
    hashed_token = TokenUtils.hash_token(payload.token)
    result = await db.execute(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == hashed_token,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > datetime.now(timezone.utc)
        )
    )
    reset_token_entry = result.scalar_one_or_none()
    if reset_token_entry is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired token"
        )
    
    # Fetch the user associated with the token
    result = await db.execute(
        select(Users).where(Users.id == reset_token_entry.user_id)
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired token"
        )
    
    # Update the user's password
    hashed_password = await run_in_threadpool(PasswordHasher.hash_password, payload.new_password)
    user.hashed_password = hashed_password
    reset_token_entry.used_at = datetime.now(timezone.utc)

    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc))
    )
    
    await db.commit()
    
    return {"message": "Password has been reset successfully."}


@router.post("/refresh-token", response_model=RefreshTokenResponse)
async def refresh_token(request: Request, response: Response, db: async_db_dependency, token_manager: token_manager_dependency):
    raw_refresh_token = request.cookies.get("refresh_token")
    if not raw_refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing"
        )
    
    hashed_refresh_token = TokenUtils.hash_token(raw_refresh_token)
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == hashed_refresh_token,
            RefreshToken.expires_at > datetime.now(timezone.utc)
        )
    )
    refresh_token_entry = result.scalar_one_or_none()
    if refresh_token_entry is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    
    if refresh_token_entry.revoked_at is not None:
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == refresh_token_entry.user_id,
                   RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc))
        )
        await db.commit()
        raise HTTPException(401, "Refresh token reuse detected")

    
    # Fetch the user associated with the refresh token
    result = await db.execute(
        select(Users).where(Users.id == refresh_token_entry.user_id)
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token"
        )

    refresh_token_entry.revoked_at = datetime.now(timezone.utc)
    new_raw_refresh_token = TokenUtils.generate_secure_token()
    new_hashed_refresh_token = TokenUtils.hash_token(new_raw_refresh_token)
    new_refresh_token_entry = RefreshToken(
        user_id=user.id,
        token_hash=new_hashed_refresh_token,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7)
    )
    db.add(new_refresh_token_entry)
    await db.commit()
    
    set_refresh_cookie(response, new_raw_refresh_token)

    access_token = token_manager.create_access_token(
        data={"sub": user.email, "id": user.id, "role": user.role},
        expires_delta=timedelta(minutes=token_manager.expire_minutes),
    )
    return RefreshTokenResponse(access_token=access_token, token_type="bearer")


@router.post("/logout")
async def logout(request: Request, response: Response, db: async_db_dependency):
    # Idempotent: revoke the presented refresh token (if any) and clear the cookie.
    raw_refresh_token = request.cookies.get("refresh_token")
    if raw_refresh_token:
        hashed = TokenUtils.hash_token(raw_refresh_token)
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.token_hash == hashed,
                   RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc))
        )
        await db.commit()
    clear_refresh_cookie(response)
    return {"message": "Logged out"}


@router.get("/me", response_model=UserOut)
async def me(current_user: current_user_dependency):
    # Protected: requires a valid "Authorization: Bearer <access_token>" header.
    return current_user