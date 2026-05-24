"""Weak-tag detection: identifies which algorithm topics the user
struggles with, so the recommender can bias toward them.

A tag is "weak" when:
  - at least 5 attempts on that tag, AND
  - accuracy on last 10 results < 50%
"""
from __future__ import annotations

from sqlmodel import Session, select

from app.models import Problem, TagStats


def update_tag_stats(session: Session, problem_id: int, solved: bool) -> None:
    """Call after grading. Updates rolling stats for each of the problem's tags."""
    problem = session.get(Problem, problem_id)
    if not problem:
        return

    for tag in problem.tags:
        row = session.get(TagStats, tag)
        if not row:
            row = TagStats(tag=tag)

        row.attempted += 1
        if solved:
            row.solved += 1

        history = list(row.last_10_results)
        history.append(solved)
        row.last_10_results = history[-10:]

        session.add(row)

    session.commit()


def is_weak_tag(stats: TagStats) -> bool:
    """Is this tag an area where the user needs more practice?"""
    if stats.attempted < 5:
        return False
    recent = stats.last_10_results or []
    if len(recent) < 3:
        return False
    accuracy = sum(recent) / len(recent)
    return accuracy < 0.5


def get_weak_tags(session: Session) -> list[str]:
    """Return all tags currently flagged as weak."""
    rows = session.exec(select(TagStats)).all()
    return [s.tag for s in rows if is_weak_tag(s)]


def get_all_tag_stats(session: Session) -> list[TagStats]:
    """Return all tag stats ordered by accuracy (worst first)."""
    rows = session.exec(select(TagStats)).all()
    def sort_key(s: TagStats) -> float:
        if not s.last_10_results:
            return 1.0
        return sum(s.last_10_results) / len(s.last_10_results)
    return sorted(rows, key=sort_key)
