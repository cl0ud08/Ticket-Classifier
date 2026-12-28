from datetime import datetime, timezone
from typing import Literal

from pydantic import ConfigDict, EmailStr, field_serializer, field_validator, model_validator
from sqlmodel import JSON, Field, SQLModel

MAX_MESSAGE_LENGTH = 5000

Category = Literal[
    "Technical Support",
    "Billing and Payments",
    "Account and Login",
    "Feature Request",
    "General Inquiry",
    "Complaint",
]
Priority = Literal["Critical", "High", "Medium", "Low"]
Sentiment = Literal["Positive", "Negative", "Neutral"]
Status = Literal["Open", "In Progress", "Resolved"]
Department = Literal[
    "Technical Team",
    "Billing Team",
    "Account Security Team",
    "Product Team",
    "Customer Care Team",
]


class TicketCreate(SQLModel):
    """What the customer sends."""

    model_config = ConfigDict(str_strip_whitespace=True)

    customer_name: str = Field(min_length=1, max_length=100)
    customer_email: EmailStr
    subject: str = Field(min_length=1, max_length=200)
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)

    @field_validator("message")
    @classmethod
    def message_has_a_letter(cls, message: str) -> str:
        if not any(character.isalpha() for character in message):
            raise ValueError("Message must contain at least one letter.")
        return message


class TicketUpdate(SQLModel):
    """What the support team can change."""

    model_config = ConfigDict(str_strip_whitespace=True)

    # All are optional, but null is not allowed.
    status: Status = None
    final_response: str = Field(default=None, min_length=1)
    needs_review: Literal[False] = None  # Staff can only clear the flag.

    @model_validator(mode="after")
    def has_a_change(self):
        if not self.model_fields_set:
            raise ValueError("Send a status, a final response or mark the ticket as reviewed.")
        return self


class Classification(SQLModel):
    """What the AI must return."""

    model_config = ConfigDict(str_strip_whitespace=True)

    category: Category
    priority: Priority
    sentiment: Sentiment
    summary: str = Field(min_length=1)
    department: Department
    suggested_response: str = Field(min_length=1)
    is_unclear: bool
    is_sensitive: bool


class Ticket(SQLModel, table=True):
    """What is stored in the database."""

    id: int | None = Field(default=None, primary_key=True)
    customer_name: str
    customer_email: str
    subject: str
    message: str

    # Filled by the AI. The safety rules can also set or raise the priority.
    category: str | None = None
    priority: str | None = None
    sentiment: str | None = None
    department: str | None = None
    summary: str | None = None
    suggested_response: str | None = None  # Draft only, never sent.

    # Until the AI succeeds, a ticket is flagged so a person looks at it.
    needs_review: bool = True
    review_reasons: list[str] = Field(
        default_factory=lambda: ["ai_failed"], sa_type=JSON
    )

    status: str = "Open"
    final_response: str | None = None  # Saved by staff. The AI never writes here.
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_serializer("created_at")
    def created_at_as_utc(self, value: datetime) -> str:
        # SQLite drops the timezone, so add it back.
        return value.replace(tzinfo=timezone.utc).isoformat()
