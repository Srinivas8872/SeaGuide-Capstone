from enum import Enum

from pydantic import BaseModel, Field


class ToolPermissionLevel(str, Enum):
    READ_ONLY = "read_only"
    WRITE_SENSITIVE = "write_sensitive"


class ToolMetadata(BaseModel):
    name: str
    description: str
    permission_level: ToolPermissionLevel
    allowed_roles: list[str]
    requires_confirmation: bool = False
    parameters: dict[str, str] = Field(default_factory=dict)


class SearchKnowledgeInput(BaseModel):
    query: str = Field(..., min_length=2, max_length=1000)


class OptionalDateInput(BaseModel):
    work_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")


class OptionalEmployeeInput(BaseModel):
    employee_id: int | None = Field(default=None, ge=1)


class HRRequestAssistanceInput(BaseModel):
    topic: str = Field(..., min_length=2, max_length=200)
    details: str = Field(..., min_length=5, max_length=2000)
    confirmed: bool = False
