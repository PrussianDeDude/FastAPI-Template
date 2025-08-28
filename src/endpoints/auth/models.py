from pydantic import BaseModel, ConfigDict, EmailStr


class AccessTokenResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    token_type: str = "Bearer"
    access_token: str
    expires_at: int
    refresh_token: str
    refresh_token_expires_at: int


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class UserUpdatePasswordRequest(BaseModel):
    password: str


class UserCreateRequest(BaseModel):
    username: str
    email: EmailStr
    password: str
