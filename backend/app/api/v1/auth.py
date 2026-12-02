
from fastapi import APIRouter, HTTPException

from app.database.connection import get_supabase_client

from app.schemas.auth import (
    SignupRequest,
    LoginRequest,
    AuthResponse
)
from fastapi import Depends
from app.core.security import get_current_user
from app.schemas.auth import RefreshTokenRequest


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


# --------------------------------------------------
# 1. SIGNUP
# --------------------------------------------------

@router.post(
    "/signup",
    response_model=AuthResponse
)
def signup(request: SignupRequest):

    try:
        client = get_supabase_client()

        response = client.auth.sign_up({
            "email": request.email,
            "password": request.password
        })

        if not response.user:
            raise HTTPException(
                status_code=400,
                detail="Unable to create user account."
            )

        session = response.session

        return {
            "message": (
                "Account created successfully. "
                "Please verify your email if confirmation is required."
            ),
            "user": {
                "id": str(response.user.id),
                "email": response.user.email
            },
            "access_token": (
                session.access_token if session else None
            ),
            "refresh_token": (
                session.refresh_token if session else None
            )
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Signup failed. Check your email and password."
        )


# --------------------------------------------------
# 2. LOGIN
# --------------------------------------------------

@router.post(
    "/login",
    response_model=AuthResponse
)
def login(request: LoginRequest):

    try:
        client = get_supabase_client()

        response = client.auth.sign_in_with_password({
            "email": request.email,
            "password": request.password
        })

        if not response.user or not response.session:
            raise HTTPException(
                status_code=401,
                detail="Authentication failed."
            )

        return {
            "message": "Login successful.",
            "user": {
                "id": str(response.user.id),
                "email": response.user.email
            },
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )


# --------------------------------------------------
# 3. CURRENT USER
# --------------------------------------------------
@router.get("/me")
def get_me(
    current_user: dict = Depends(get_current_user)
):
    return {
        "message": "Authenticated successfully.",
        "user": current_user
    }

@router.post("/refresh")
def refresh_token(request: RefreshTokenRequest):

    try:
        client = get_supabase_client()

        response = client.auth.refresh_session(
            request.refresh_token
        )

        if not response.session or not response.user:
            raise HTTPException(
                status_code=401,
                detail="Unable to refresh session."
            )

        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
            "token_type": "bearer",
            "user": {
                "id": str(response.user.id),
                "email": response.user.email
            }
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired refresh token."
        )