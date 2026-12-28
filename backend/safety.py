"""Fixed rules that back up the AI. They can raise the priority but never lower it."""

import re

from models import Classification, Priority

PRIORITIES: list[Priority] = ["Low", "Medium", "High", "Critical"]

RULES: dict[Priority, list[str]] = {
    "Critical": [
        "hack",
        "hacked",
        "hacker",
        "hacking",
        "unauthorized",
        "unauthorised",
        "suspicious",
        "unfamiliar",
        "phishing",
        "stolen",
        "accessed my account",
        "500 error",
        "error 500",
        "site is down",
        "website is down",
    ],
    "High": [
        "refund",
        "refunds",
        "refunded",
        "charged twice",
        "double charged",
        "double-charged",
        "deducted twice",
    ],
}


def contains(text: str, phrase: str) -> bool:
    """Look for whole words in any case. The words may be split over two lines."""
    words = r"\s+".join(re.escape(word) for word in phrase.split())
    return re.search(rf"\b{words}\b", text, re.IGNORECASE) is not None


def match_rules(subject: str, message: str) -> Priority | None:
    """Return the highest priority that the rules ask for, or None if no rule matches."""
    for priority, phrases in RULES.items():
        if any(
            contains(text, phrase) for text in (subject, message) for phrase in phrases
        ):
            return priority
    return None


def highest_priority(*priorities: Priority | None) -> Priority | None:
    known = [priority for priority in priorities if priority is not None]
    return max(known, key=PRIORITIES.index, default=None)


def find_review_reasons(
    rule_priority: Priority | None,
    final_priority: Priority | None,
    result: Classification | None,
    ai_failed: bool,
) -> list[str]:
    """List why a person must check the ticket. There is no result until the AI succeeds."""
    checks = {
        "rule_matched": rule_priority is not None,
        "urgent": final_priority == "Critical",
        "sensitive": result is not None and result.is_sensitive,
        "unclear": result is not None and result.is_unclear,
        "ai_failed": ai_failed,
    }
    return [reason for reason, applies in checks.items() if applies]
