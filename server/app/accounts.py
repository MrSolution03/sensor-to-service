"""Accounts and sign-in, with sessions on the server and an HttpOnly cookie."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import security
from app.config import get_settings
from app.db import Db
from app.models import AuthSession, ProgressItem, User
from app.schemas import (
    DeleteAccountIn,
    ExportOut,
    LoginIn,
    PasswordChangeIn,
    RegisterIn,
    UserOut,
)

router = APIRouter(prefix="/api/auth", tags=["accounts"])
COOKIE = "s2s_session"
Token = Annotated[str | None, Cookie(alias=COOKIE)]


def current_user(db: Db, token: Token = None) -> User:
    if token:
        user = db.scalar(
            select(User)
            .join(AuthSession, AuthSession.user_id == User.id)
            .where(
                AuthSession.token_hash == security.sha256(token),
                AuthSession.expires_at > datetime.now(UTC),
            )
        )
        if user:
            return user
    raise HTTPException(401, "Sign in to continue.")


CurrentUser = Annotated[User, Depends(current_user)]


def start_session(db: Session, response: Response, user: User) -> None:
    settings, now, token = get_settings(), datetime.now(UTC), security.new_session_token()
    db.execute(delete(AuthSession).where(AuthSession.expires_at <= now))
    db.add(
        AuthSession(
            token_hash=security.sha256(token),
            user_id=user.id,
            expires_at=now + timedelta(days=settings.session_days),
        )
    )
    response.set_cookie(
        COOKIE,
        token,
        max_age=settings.session_days * 86400,
        httponly=True,  # page scripts cannot read it
        secure=settings.is_production,
        samesite="lax",
        path="/",
    )


@router.post("/register", status_code=201)
def register(body: RegisterIn, request: Request, response: Response, db: Db) -> UserOut:
    if not get_settings().allow_registration:
        raise HTTPException(403, "New accounts are closed on this server.")
    security.limit("register", security.client_ip(request), 10, 3600)
    user = User(
        email=body.email,
        display_name=body.display_name.strip() or body.email,
        password_hash=security.hash_password(body.password),
    )
    db.add(user)
    try:
        db.flush()  # the UNIQUE rule decides, so two sign-ups at once cannot both win
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists.") from None
    db.refresh(user)
    start_session(db, response, user)
    db.commit()
    return UserOut.model_validate(user)


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Db) -> UserOut:
    security.limit("login-ip", security.client_ip(request), 30, 900)
    security.limit("login-email", body.email, 10, 900)
    user = db.scalar(select(User).where(User.email == body.email))
    if not security.verify_password(body.password, user.password_hash if user else None):
        raise HTTPException(401, "The email or password is not correct.")
    start_session(db, response, user)
    db.commit()
    return UserOut.model_validate(user)


@router.post("/logout", status_code=204)
def logout(response: Response, db: Db, token: Token = None) -> None:
    if token:
        db.execute(delete(AuthSession).where(AuthSession.token_hash == security.sha256(token)))
        db.commit()
    response.delete_cookie(COOKIE, path="/")


@router.get("/me")
def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


def confirm(user: User, password: str) -> None:
    security.limit("login-email", user.email, 10, 900)
    if not security.verify_password(password, user.password_hash):
        raise HTTPException(403, "The current password is not correct.")


@router.post("/password", status_code=204)
def change_password(body: PasswordChangeIn, response: Response, user: CurrentUser, db: Db) -> None:
    confirm(user, body.current_password)
    user.password_hash = security.hash_password(body.new_password)
    # Sign out everywhere, then keep this browser signed in.
    db.execute(delete(AuthSession).where(AuthSession.user_id == user.id))
    start_session(db, response, user)
    db.commit()


@router.get("/export")
def export(user: CurrentUser, db: Db) -> ExportOut:
    items = db.scalars(select(ProgressItem).where(ProgressItem.user_id == user.id)).all()
    return ExportOut.model_validate({"user": user, "items": items}, from_attributes=True)


@router.post("/delete", status_code=204)
def delete_account(body: DeleteAccountIn, response: Response, user: CurrentUser, db: Db) -> None:
    confirm(user, body.password)
    db.execute(delete(User).where(User.id == user.id))  # sessions and progress go with it
    db.commit()
    response.delete_cookie(COOKIE, path="/")
