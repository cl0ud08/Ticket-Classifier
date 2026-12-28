import logging

from sqlmodel import Session, select

import ai
import safety
from models import Classification, Ticket, TicketCreate, TicketUpdate

logger = logging.getLogger(__name__)


def create_ticket(session: Session, data: TicketCreate) -> Ticket:
    # Save first, so the ticket is kept even if the AI fails.
    ticket = Ticket(**data.model_dump())
    apply_safety(ticket)
    save(session, ticket)
    classify_ticket(session, ticket)
    return ticket


def classify_ticket(session: Session, ticket: Ticket) -> None:
    try:
        result = ai.classify(ticket.subject, ticket.message)
    except Exception:
        # Whatever went wrong, the saved ticket keeps its "ai_failed" reason.
        logger.exception("AI classification failed for ticket %s", ticket.id)
        return

    # Staff may have changed the ticket during the AI call, so load it again.
    session.refresh(ticket)
    ticket.sqlmodel_update(result.model_dump(exclude={"is_unclear", "is_sensitive"}))
    apply_safety(ticket, result)
    save(session, ticket)


def apply_safety(ticket: Ticket, result: Classification | None = None) -> None:
    """Raise the priority if a rule matches and work out if a person must check the ticket."""
    rule_priority = safety.match_rules(ticket.subject, ticket.message)
    ticket.priority = safety.highest_priority(ticket.priority, rule_priority)
    ticket.review_reasons = safety.find_review_reasons(rule_priority, ticket.priority, result)
    ticket.needs_review = bool(ticket.review_reasons)


def update_ticket(session: Session, ticket: Ticket, data: TicketUpdate) -> Ticket:
    ticket.sqlmodel_update(data.model_dump(exclude_unset=True))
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
