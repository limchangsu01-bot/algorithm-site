"""Editorial generation — cached per problem."""
from __future__ import annotations

from datetime import datetime

from sqlmodel import Session

from app.llm import client as llm
from app.llm.prompts import build_editorial_prompt
from app.models import Editorial, Problem


async def get_or_create(session: Session, problem_id: int) -> str:
    """Return editorial markdown, generating via LLM if first request."""
    existing = session.get(Editorial, problem_id)
    if existing:
        return existing.content_md

    problem = session.get(Problem, problem_id)
    if not problem:
        return "문제를 찾을 수 없습니다."

    prompt = build_editorial_prompt(
        statement=problem.statement_md,
        tags=problem.tags,
        model_solution=problem.model_solution,
        difficulty_rating=problem.difficulty_rating,
    )
    content = await llm.chat(prompt, heavy=False)
    content = content.strip()

    row = Editorial(
        problem_id=problem_id,
        content_md=content,
        generated_at=datetime.utcnow(),
    )
    session.add(row)
    session.commit()
    return content
