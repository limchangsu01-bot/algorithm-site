"""SM-2 Spaced Repetition System.

Quality mapping (auto-derived from submission results):
  AC on first try   -> 5
  AC after hints    -> 4
  AC after WA retry -> 3
  WA / gave up      -> 1
"""
from __future__ import annotations

from datetime import datetime, timedelta

from sqlmodel import Session, select

from app.models import ReviewCard


def _ensure_card(session: Session, problem_id: int) -> ReviewCard:
    card = session.get(ReviewCard, problem_id)
    if not card:
        card = ReviewCard(problem_id=problem_id)
        session.add(card)
        session.commit()
        session.refresh(card)
    return card


def update_review(session: Session, problem_id: int, quality: int) -> ReviewCard:
    """Apply SM-2 algorithm and return updated card."""
    card = _ensure_card(session, problem_id)
    quality = max(0, min(5, quality))

    if quality < 3:
        card.repetitions = 0
        card.interval_days = 0  # WA/fail -> immediately due for review
    else:
        if card.repetitions == 0:
            card.interval_days = 1
        elif card.repetitions == 1:
            card.interval_days = 3
        else:
            card.interval_days = round(card.interval_days * card.ease)
        card.repetitions += 1

    card.ease = max(1.3, card.ease + 0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    card.due_date = datetime.utcnow() + timedelta(days=card.interval_days)

    session.add(card)
    session.commit()
    session.refresh(card)
    return card


def get_due_cards(session: Session) -> list[ReviewCard]:
    """Return cards due for review (due_date <= now), oldest first."""
    now = datetime.utcnow()
    return list(session.exec(
        select(ReviewCard)
        .where(ReviewCard.due_date <= now)
        .order_by(ReviewCard.due_date)
    ).all())


def get_all_cards(session: Session) -> tuple[list[ReviewCard], list[ReviewCard]]:
    """Return (due_now, upcoming) card lists."""
    now = datetime.utcnow()
    all_cards = list(session.exec(
        select(ReviewCard).order_by(ReviewCard.due_date)
    ).all())
    due = [c for c in all_cards if c.due_date <= now]
    upcoming = [c for c in all_cards if c.due_date > now]
    return due, upcoming
