"""Hint, code-review, and editorial endpoints (HTMX partials)."""
from __future__ import annotations

import markdown

from fastapi import APIRouter, Depends, Request
from app.templates_env import _strip_latex
from fastapi.responses import HTMLResponse
from sqlmodel import Session

from app.db import get_session
from app.models import Submission
from app.services.hint import get_or_create_hint, get_review

router = APIRouter()

_MD_EXT = ["fenced_code", "tables", "nl2br"]


def _render(text: str) -> str:
    return markdown.markdown(_strip_latex(text), extensions=_MD_EXT)


@router.get("/problems/{problem_id}/hint/{tier}", response_class=HTMLResponse)
async def hint(
    problem_id: int,
    tier: int,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    text = await get_or_create_hint(session, problem_id, tier)
    html = _render(text)
    return HTMLResponse(
        f'<div class="bg-amber-50 border border-amber-200 rounded p-3 text-sm">'
        f'<span class="font-semibold text-amber-700">힌트 {tier}:</span>'
        f'<div class="md-rendered mt-1">{html}</div>'
        f'</div>'
    )


@router.get("/submissions/{submission_id}/review", response_class=HTMLResponse)
async def review(
    submission_id: int,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    sub = session.get(Submission, submission_id)
    if not sub:
        return HTMLResponse("제출을 찾을 수 없습니다.", status_code=404)

    text = await get_review(
        session,
        problem_id=sub.problem_id,
        user_code=sub.code,
        verdict=sub.verdict,
        runtime_ms=sub.runtime_ms,
    )
    html = _render(text)
    return HTMLResponse(
        f'<div class="bg-blue-50 border border-blue-200 rounded p-4 text-sm md-rendered">'
        f'{html}</div>'
    )


