
from pydantic import BaseModel, Field


class SignupRequest(BaseModel):
    email: str = Field(..., description="User email address")
    password: str = Field(
        ...,
        min_length=8,
        description="Password must contain at least 8 characters"
    )

class RefreshTokenRequest(BaseModel):
    refresh_token: str


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthUser(BaseModel):
    id: str
    email: str | None = None


class AuthResponse(BaseModel):
    message: str
    user: AuthUser
    access_token: str | None = None
    refresh_token: str | None = None
    token_type: str = "bearer"
