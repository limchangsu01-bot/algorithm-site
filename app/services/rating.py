"""Elo rating system for tracking user skill.

Adapts K-factor based on current rating:
  - Below 1400: K=40 (fast learning)
  - 1400-1800:  K=32 (standard)
  - Above 1800: K=20 (stable)
"""
from __future__ import annotations

import math
from datetime import datetime

from sqlmodel import Session

from app.models import RatingHistory, UserRating


def _k_factor(rating: int) -> int:
    if rating < 1400:
        return 40
    if rating < 1800:
        return 32
    return 20


def _expected_score(user_rating: int, problem_rating: int) -> float:
    """Probability of solving based on rating gap."""
    return 1.0 / (1.0 + math.pow(10, (problem_rating - user_rating) / 400.0))


def update_elo(session: Session, problem_rating: int, solved: bool) -> int:
    """Update user rating after a submission and return the new rating.

    `solved` = True for AC on first attempt, False otherwise.
    """
    row = session.get(UserRating, 1)
    if not row:
        row = UserRating(id=1, rating=1200)
        session.add(row)

    expected = _expected_score(row.rating, problem_rating)
    actual = 1.0 if solved else 0.0
    k = _k_factor(row.rating)

    new_rating = round(row.rating + k * (actual - expected))
    new_rating = max(100, new_rating)  # floor

    row.rating = new_rating
    row.updated_at = datetime.utcnow()
    session.add(row)

    history = RatingHistory(
        rating=new_rating,
        problem_id=None,
        verdict="AC" if solved else "WA",
    )
    session.add(history)
    session.commit()
    return new_rating
