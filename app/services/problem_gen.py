"""Orchestrates problem generation: prompt -> LLM -> validate -> save.

NOTE: In M2 we trust the LLM's testcases. In M3 we will run the
model_solution through the Docker sandbox to verify them.
"""
from __future__ import annotations

from sqlmodel import Session, select

from app.llm import client as llm
from app.llm.prompts import (
    ALLOWED_TAGS,
    build_problem_prompt,
    system_message_for_problem_gen,
)
from app.categories import CATEGORIES, CATEGORY_NAMES, tags_to_categories
from app.models import Problem, UserRating


class GeneratedProblemInvalid(ValueError):
    """LLM returned data we could not accept."""


REQUIRED_FIELDS = {
    "title", "statement_md", "tags", "difficulty_rating",
    "time_limit_ms", "memory_limit_mb",
    "input_format", "output_format",
    "testcases", "model_solution",
}


def _validate(payload: dict) -> None:
    missing = REQUIRED_FIELDS - payload.keys()
    if missing:
        raise GeneratedProblemInvalid(f"missing fields: {sorted(missing)}")
    if not isinstance(payload["tags"], list) or not payload["tags"]:
        raise GeneratedProblemInvalid("tags must be a non-empty list")
    bad = [t for t in payload["tags"] if t not in ALLOWED_TAGS]
    if bad:
        raise GeneratedProblemInvalid(f"tags not in vocabulary: {bad}")
    if not isinstance(payload["testcases"], list) or len(payload["testcases"]) < 2:
        raise GeneratedProblemInvalid("need >= 2 testcases")
    for i, tc in enumerate(payload["testcases"]):
        if not isinstance(tc, dict) or "input" not in tc or "output" not in tc:
            raise GeneratedProblemInvalid(f"testcase #{i} malformed")


def _recent_summaries(session: Session, limit: int = 10) -> list[str]:
    """Return title + first 80 chars of statement for recent problems,
    so the LLM has enough context to avoid thematic duplicates."""
    rows = session.exec(
        select(Problem).order_by(Problem.id.desc()).limit(limit)
    ).all()
    return [
        f"{p.title}: {p.statement_md[:80]}"
        for p in rows
    ]


def _target_rating(session: Session) -> int:
    """If user peeked at a solution (penalty), keep same difficulty. Otherwise use Elo."""
    row = session.get(UserRating, 1)
    if not row:
        return 1200
    if row.penalty_rating is not None:
        locked = row.penalty_rating
        row.penalty_rating = None
        session.add(row)
        session.commit()
        return locked
    return row.rating


def _pick_category(session: Session) -> str:
    """Round-robin through 8 categories based on least-generated count."""
    all_problems = session.exec(select(Problem)).all()
    counts = {cat: 0 for cat in CATEGORY_NAMES}
    for p in all_problems:
        for cat in tags_to_categories(p.tags):
            counts[cat] += 1
    return min(counts, key=counts.get)


async def generate_and_save(
    session: Session,
    *,
    target_rating: int | None = None,
    weak_tags: list[str] | None = None,
    target_category: str | None = None,
) -> Problem:
    target = target_rating or _target_rating(session)
    category = target_category or _pick_category(session)
    prompt = build_problem_prompt(
        target_rating=target,
        weak_tags=weak_tags or [],
        recent_titles=_recent_summaries(session),
        target_category=category,
    )
    payload = await llm.chat_json(
        prompt,
        heavy=True,
        system=system_message_for_problem_gen(),
    )
    _validate(payload)

    problem = Problem(
        title=payload["title"],
        statement_md=payload["statement_md"],
        tags=payload["tags"],
        difficulty_rating=int(payload["difficulty_rating"]),
        time_limit_ms=int(payload["time_limit_ms"]),
        memory_limit_mb=int(payload["memory_limit_mb"]),
        input_format=payload["input_format"],
        output_format=payload["output_format"],
        testcases=payload["testcases"],
        model_solution=payload["model_solution"],
    )
    session.add(problem)
    session.commit()
    session.refresh(problem)
    return problem
