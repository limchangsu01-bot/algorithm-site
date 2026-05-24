"""Progressive hint service — 3-tier hints via LLM."""
from __future__ import annotations

from datetime import datetime

from sqlmodel import Session, select

from app.llm import client as llm
from app.llm.prompts import build_hint_prompt, build_review_prompt
from app.models import HintProgress, Problem

MAX_TIER = 3


async def get_or_create_hint(
    session: Session,
    problem_id: int,
    tier: int,
) -> str:
    """Return the hint text for the given tier, generating if needed."""
    tier = max(1, min(tier, MAX_TIER))
    problem = session.get(Problem, problem_id)
    if not problem:
        return "문제를 찾을 수 없습니다."

    existing = session.exec(
        select(HintProgress).where(
            HintProgress.problem_id == problem_id,
            HintProgress.tier == tier,
        )
    ).first()

    if existing:
        return existing.hint_text

    prompt = build_hint_prompt(
        statement=problem.statement_md,
        tags=problem.tags,
        tier=tier,
    )
    hint_text = await llm.chat(prompt, heavy=False)
    hint_text = hint_text.strip()

    row = HintProgress(
        problem_id=problem_id,
        tier=tier,
        hint_text=hint_text,
        opened_at=datetime.utcnow(),
    )
    session.add(row)
    session.commit()
    return hint_text


async def get_review(
    session: Session,
    problem_id: int,
    user_code: str,
    verdict: str,
    runtime_ms: int | None,
) -> str:
    """Generate AI code review for a submission."""
    problem = session.get(Problem, problem_id)
    if not problem:
        return "문제를 찾을 수 없습니다."

    prompt = build_review_prompt(
        statement=problem.statement_md,
        user_code=user_code,
        verdict=verdict,
        runtime_ms=runtime_ms,
    )
    review = await llm.chat(prompt, heavy=False)
    return review.strip()
