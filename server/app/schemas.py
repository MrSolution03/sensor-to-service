"""Request and response shapes. Unknown fields are refused, not ignored."""

import json
from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, TypeAdapter, model_validator


def _email(value: str) -> str:
    # Loose on purpose: only sending mail proves an address, and this site sends none.
    value = value.strip().lower()
    local, _, domain = value.partition("@")
    if not local or "." not in domain or any(c.isspace() for c in value) or "@" in domain:
        raise ValueError("Enter an email address such as name@example.com")
    return value


Email = Annotated[str, Field(max_length=254), AfterValidator(_email)]
NewPassword = Annotated[str, Field(min_length=12, max_length=128)]
AnyPassword = Annotated[str, Field(max_length=128)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RegisterIn(Strict):
    email: Email
    display_name: str = Field(min_length=1, max_length=80)
    password: NewPassword


class LoginIn(Strict):
    email: Email
    password: AnyPassword


class PasswordChangeIn(Strict):
    current_password: AnyPassword
    new_password: NewPassword


class DeleteAccountIn(Strict):
    password: AnyPassword


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    email: str
    display_name: str
    created_at: datetime


class LogEntry(Strict):
    l: str = Field(max_length=20)  # lesson  # noqa: E741
    w: str = Field(max_length=200)  # what was observed
    v: str = Field(default="", max_length=60)  # value and unit
    e: Literal["s", "m", "u"]  # simulated, measured, not verified
    t: int = Field(ge=0, lt=2**53)
    id: str = Field(max_length=40)


Choice = Annotated[int, Field(strict=True, ge=0, le=20)]
VALUES: dict[str, TypeAdapter] = {
    "done": TypeAdapter(Annotated[int, Field(strict=True, ge=0, lt=2**53)]),
    "quiz": TypeAdapter(
        Annotated[dict[Annotated[str, Field(pattern=r"^\d{1,2}$")], Choice], Field(max_length=20)]
    ),
    "notes": TypeAdapter(Annotated[str, Field(max_length=20_000)]),
    "code": TypeAdapter(Annotated[str, Field(max_length=50_000)]),
    "log": TypeAdapter(LogEntry),
    "meta": TypeAdapter(Annotated[str, Field(max_length=80)]),
}


class Item(Strict):
    kind: Literal["done", "quiz", "notes", "code", "log", "meta"]
    key: str = Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9._/-]+$")
    value: Any = None  # null deletes the item

    @model_validator(mode="after")
    def check_value(self) -> "Item":
        if self.value is not None:
            VALUES[self.kind].validate_python(self.value)
            if "\\u0000" in json.dumps(self.value):  # PostgreSQL cannot store this character
                raise ValueError("The text contains a character that cannot be stored")
        return self


class ItemsIn(Strict):
    items: list[Item] = Field(min_length=1, max_length=300)


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    kind: str
    key: str
    value: Any
    updated_at: datetime


class ItemsOut(BaseModel):
    items: list[ItemOut]


class ExportOut(ItemsOut):
    user: UserOut
