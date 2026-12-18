from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EmployeeBase(BaseModel):
    """Shared Pydantic fields for Employee validation."""

    employee_id: str = Field(..., min_length=1, max_length=50)
    full_name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=255)
    department: str = Field(..., min_length=1, max_length=100)
    is_active: bool = True


class EmployeeCreate(EmployeeBase):
    """Schema for validating new Employee input."""
    pass


class EmployeeRead(EmployeeBase):
    """Schema for serializing Employee records from ORM."""

    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
