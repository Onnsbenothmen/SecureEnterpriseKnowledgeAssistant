from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

from src.api.capabilities import CAPABILITIES

CAPABILITY_NAMES = set(CAPABILITIES)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=1, max_length=200)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    conversation_id: str | None = None


class NewConversationRequest(BaseModel):
    title: str = Field(default="Nouvelle conversation", max_length=160)


class DocumentUpdateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    category: str | None = Field(default=None, max_length=100)
    department: str | None = None
    confidentiality: str | None = None
    allowed_roles: list[str] | None = None


class UserCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=200)
    role: str
    department: str
    job_title: str = Field(default="", max_length=120)

    @field_validator("email")
    @classmethod
    def _email(cls, value: str) -> str:
        if "@" not in value or "." not in value.split("@")[-1]:
            raise ValueError("Adresse e-mail invalide")
        return value.strip().lower()


class UserUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=200)
    role: str | None = None
    department: str | None = None
    job_title: str | None = Field(default=None, max_length=120)
    is_active: bool | None = None


class CapabilitiesRequest(BaseModel):
    capabilities: dict[str, bool]

    @field_validator("capabilities")
    @classmethod
    def _keys(cls, value: dict[str, bool]) -> dict[str, bool]:
        unknown = set(value) - CAPABILITY_NAMES
        if unknown:
            raise ValueError(f"Capacités inconnues: {', '.join(sorted(unknown))}")
        return value


class EvaluationResult(BaseModel):
    available: bool
    message: str = ""
    data: dict[str, Any] | None = None
    running: bool = False
