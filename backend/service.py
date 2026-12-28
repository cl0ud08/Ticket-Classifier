import logging
from threading import Lock

from sqlmodel import Session, col, or_, select

import ai
import safety
from models import Category, Classification, Priority, Ticket, TicketCreate, TicketUpdate

logger = logging.getLogger(__name__)

# Ids of the tickets being analyzed right now, so the AI is not called twice for one ticket.
analyzing: set[int | None] = set()
analyzing_lock = Lock()

SEARCHED = [
    col(Ticket.customer_name),
    col(Ticket.customer_email),
    col(Ticket.subject),
    col(Ticket.message),
    col(Ticket.summary),
]


def create_ticket(session: Session, data: TicketCreate) -> Ticket:
    # Save first, so the ticket is kept even if the AI fails.
    ticket = Ticket(**data.model_dump())
    apply_safety(ticket)
    ticket.needs_review = True  # Until it is analyzed.
    save(session, ticket)
    classify_ticket(session, ticket)
    return ticket


def classify_ticket(session: Session, ticket: Ticket) -> bool:
    """Analyze a ticket. Returns False if another request is already analyzing it."""
    ticket_id = ticket.id
    with analyzing_lock:
        if ticket_id in analyzing:
            return False
        analyzing.add(ticket_id)
    try:
        # Another request may have just finished the analysis.
        session.refresh(ticket)
        if ticket.category is None:
            run_analysis(session, ticket)
        return True
    finally:
        analyzing.discard(ticket_id)


def run_analysis(session: Session, ticket: Ticket) -> None:
    try:
        result = ai.classify(ticket.subject, ticket.message)
    except Exception:
        logger.exception("AI classification failed for ticket %s", ticket.id)
        result = None

    # Staff may have changed the ticket during the AI call, so load it again.
    session.refresh(ticket)
    if result is not None:
        ticket.sqlmodel_update(result.model_dump(exclude={"is_unclear", "is_sensitive"}))
        apply_safety(ticket, result)
    elif "ai_failed" not in ticket.review_reasons:
        apply_safety(ticket, ai_failed=True)
    save(session, ticket)


def apply_safety(
    ticket: Ticket, result: Classification | None = None, ai_failed: bool = False
) -> None:
    """Raise the priority if a rule matches and work out if a person must check the ticket."""
    rule_priority = safety.match_rules(ticket.subject, ticket.message)
    ticket.priority = safety.highest_priority(ticket.priority, rule_priority)
    ticket.review_reasons = safety.find_review_reasons(
        rule_priority, ticket.priority, result, ai_failed
    )
    ticket.needs_review = bool(ticket.review_reasons)


def update_ticket(session: Session, ticket: Ticket, data: TicketUpdate) -> Ticket:
    ticket.sqlmodel_update(data.model_dump(exclude_unset=True))
    save(session, ticket)
    return ticket


def save(session: Session, ticket: Ticket) -> None:
    session.add(ticket)
    session.commit()
    session.refresh(ticket)


def list_tickets(
    session: Session,
    category: Category | None = None,
    priority: Priority | None = None,
    needs_review: bool | None = None,
    search: str = "",
) -> list[Ticket]:
    """List the newest tickets first. A ticket must match every filter that is set."""
    query = select(Ticket).order_by(col(Ticket.id).desc())
    if category is not None:
        query = query.where(Ticket.category == category)
    if priority is not None:
        query = query.where(Ticket.priority == priority)
    if needs_review is not None:
        query = query.where(Ticket.needs_review == needs_review)
    if text := search.strip():
        query = query.where(or_(*(column.icontains(text, autoescape=True) for column in SEARCHED)))
    return list(session.exec(query).all())


def get_ticket(session: Session, ticket_id: int) -> Ticket | None:
    return session.get(Ticket, ticket_id)
