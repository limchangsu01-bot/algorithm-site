"""Decides which problem to serve next.

Strategy (weighted score):
  1. Unsolved problems in DB with rating near user rating (prefer +100~+200 stretch)
  2. Weak-tag problems get 2x weight
  3. If nothing good in DB, generate a fresh problem via LLM

We keep it simple: no fancy ML, just a scoring function.
"""
from __future__ import annotations

import random

from sqlmodel import Session, select

from app.models import Problem, Submission, UserRating
from app.services.weakness import get_weak_tags


def _user_rating(session: Session) -> int:
    row = session.get(UserRating, 1)
    return row.rating if row else 1200


def _solved_ids(session: Session) -> set[int]:
    rows = session.exec(
        select(Submission.problem_id).where(Submission.verdict == "AC")
    ).all()
    return set(rows)


def pick_next(session: Session) -> Problem | None:
    """Pick the best unsolved problem from DB, or None if should generate new."""
    rating = _user_rating(session)
    solved = _solved_ids(session)
    weak = set(get_weak_tags(session))

    all_problems = session.exec(select(Problem)).all()
    candidates = [p for p in all_problems if p.id not in solved]

    if not candidates:
        return None

    def score(p: Problem) -> float:
        diff = abs(p.difficulty_rating - (rating + 100))
        rating_score = max(0, 500 - diff) / 500
        tag_overlap = len(set(p.tags) & weak)
        weak_bonus = tag_overlap * 0.3
        jitter = random.random() * 0.1
        return rating_score + weak_bonus + jitter

    candidates.sort(key=score, reverse=True)
    return candidates[0]
