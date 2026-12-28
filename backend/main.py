from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlmodel import Session

import service
from database import create_tables, get_session
from models import Category, Priority, Ticket, TicketCreate, TicketUpdate


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(title="Support Ticket Classifier", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)

SessionDep = Annotated[Session, Depends(get_session)]
TicketId = Annotated[int, Path(ge=1, le=2**63 - 1)]  # The largest number SQLite can store.


def error_message(field: str, error: dict) -> str:
    """Turn a validation error into a sentence a user can understand."""
    label = field.replace("_", " ").capitalize()
    value = error.get("input")
    is_blank = value is None or (isinstance(value, str) and not value.strip())

    if error["type"] == "json_invalid":
        return "The request is not valid JSON."
    if error["type"] == "missing" or is_blank:
        return f"{label} is required."
    if error["type"] == "string_too_long":
        return f"{label} must be {error['ctx']['max_length']} characters or fewer."
    if error["type"] == "string_type":
        return f"{label} must be text."
    if field == "customer_email":
        return "Customer email must be a valid email address."
    if field == "needs_review":
        return "Needs review can only be set to false."
    return error["msg"].removeprefix("Value error, ")


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    errors = {}
    for error in exc.errors():
        is_bad_json = error["type"] == "json_invalid"
        field = "body" if is_bad_json else str(error["loc"][-1])
        errors[field] = error_message(field, error)
    return JSONResponse(
        status_code=422,
        content={"detail": " ".join(errors.values()), "errors": errors},
    )


@app.post("/tickets", status_code=201)
def create_ticket(data: TicketCreate, session: SessionDep) -> Ticket:
    return service.create_ticket(session, data)


@app.get("/tickets")
def list_tickets(
    session: SessionDep,
    category: Category | None = None,
    priority: Priority | None = None,
    needs_review: bool | None = None,
    search: str = "",
) -> list[Ticket]:
    return service.list_tickets(session, category, priority, needs_review, search)


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: TicketId, session: SessionDep) -> Ticket:
    ticket = service.get_ticket(session, ticket_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    return ticket


@app.patch("/tickets/{ticket_id}")
def update_ticket(ticket_id: TicketId, data: TicketUpdate, session: SessionDep) -> Ticket:
    return service.update_ticket(session, get_ticket(ticket_id, session), data)


@app.post("/tickets/{ticket_id}/analyze")
def retry_analysis(ticket_id: TicketId, session: SessionDep) -> Ticket:
    ticket = get_ticket(ticket_id, session)
    if ticket.category is not None:
        raise HTTPException(status_code=409, detail="Ticket is already analyzed.")
    if not service.classify_ticket(session, ticket):
        raise HTTPException(status_code=409, detail="Ticket is already being analyzed.")
    return ticket
