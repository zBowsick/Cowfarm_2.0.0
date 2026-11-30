from pydantic import BaseModel, EmailStr, Field


class RecuperarPasswordRequest(BaseModel):
    email: EmailStr


class RestablecerPasswordRequest(BaseModel):
    token: str
    password: str = Field(min_length=6, max_length=128)
