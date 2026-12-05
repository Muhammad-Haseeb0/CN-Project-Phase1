from datetime import datetime
from typing import Annotated, Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator

Severity = Literal["Low", "Medium", "High", "Critical"]
Status = Literal["Pending", "Verified", "Fixed", "Rejected"]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Target = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
Contact = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\+?[0-9]{7,15}$")]


class BugCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title
    target: Target
    severity: Severity
    description: Description
    contact_number: Contact


class BugUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Title | None = None
    target: Target | None = None
    severity: Severity | None = None
    description: Description | None = None
    contact_number: Contact | None = None

    @model_validator(mode="after")
    def validate_fields(self):
        changes = self.model_dump(exclude_unset=True)
        if not changes or any(value is None for value in changes.values()):
            raise ValueError("Supply at least one field, and omit fields you do not want to change")
        return self


class BugStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["Verified", "Fixed", "Rejected"]


class BugOut(BaseModel):
    id: int
    user_id: int
    title: str
    target: str
    severity: Severity
    description: str
    contact_number: str
    status: Status
    created_at: datetime


class HealthOut(BaseModel):
    hostname: str
    ip: str
    database: bool


class WhoAmIOut(BaseModel):
    client_ip: str
    server_ip: str
    connection: Literal["local", "remote"]


T = TypeVar("T")


class Success(BaseModel, Generic[T]):
    data: T
    success: Literal[True] = True
    error: None = None


class ErrorDetail(BaseModel):
    message: str
    fields: list[str] | None = None


class Failure(BaseModel):
    error: ErrorDetail
    success: Literal[False] = False
    data: None = None
