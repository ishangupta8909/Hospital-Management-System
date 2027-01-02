from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator



# --- Departments ---

class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    is_active: bool


class DepartmentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(
        ...,
        min_length=2,
        max_length=120,
    )
class LoginRequest(BaseModel):

    password: str = Field(
        ...,
        min_length=1,
        max_length=200,
    )


class ChangePasswordRequest(BaseModel):

    current_password: str = Field(
        ...,
        min_length=1,
        max_length=200,
    )

    new_password: str = Field(
        ...,
        min_length=8,
        max_length=72,
    )

    @field_validator("new_password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:

        if len(value.encode("utf-8")) > 72:
            raise ValueError(
                "Password must not exceed 72 UTF-8 bytes."
            )

        return value


class AuthStatusResponse(BaseModel):

    authenticated: bool

    role: str = "staff"

    clinic_name: str