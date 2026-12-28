import logging

from sqlmodel import Session, select

import ai
from models import Ticket, TicketCreate, TicketUpdate

logger = logging.getLogger(__name__)


def create_ticket(session: Session, data: TicketCreate) -> Ticket:
    # Save first, so the ticket is kept even if the AI fails.
    ticket = Ticket(**data.model_dump())
    save(session, ticket)
    classify_ticket(session, ticket)
    return ticket


def classify_ticket(session: Session, ticket: Ticket) -> None:
    try:
        result = ai.classify(ticket.subject, ticket.message)
    except Exception:
        # Whatever went wrong, the saved ticket stays flagged as "ai_failed".
        logger.exception("AI classification failed for ticket %s", ticket.id)
        return

    ticket.sqlmodel_update(result.model_dump())
    ticket.needs_review = False
    ticket.review_reasons = []
    save(session, ticket)


def update_ticket(session: Session, ticket: Ticket, data: TicketUpdate) -> Ticket:
    ticket.sqlmodel_update(data.model_dump())
    save(session, ticket)
    return ticket


def save(session: Session, ticket: Ticket) -> None:
    session.add(ticket)
    session.commit()
    session.refresh(ticket)


def list_tickets(session: Session) -> list[Ticket]:
    newest_first = select(Ticket).order_by(Ticket.id.desc())
    return list(session.exec(newest_first).all())


def get_ticket(session: Session, ticket_id: int) -> Ticket | None:
    return session.get(Ticket, ticket_id)
