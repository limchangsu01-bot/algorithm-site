"""Problem list, detail, and generation endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlmodel import Session, select

from typing import Optional

from app.categories import CATEGORY_NAMES, tag_to_category
from app.db import get_session
from app.models import Problem, Submission, UserRating
from app.templates_env import templates
from app.services import problem_gen
from app.services.recommender import pick_next
from app.services.weakness import get_weak_tags

router = APIRouter(prefix="/problems")


def _best_verdicts(session: Session) -> dict[int, str]:
    """For each problem, return the best verdict (AC > WA > others)."""
    subs = session.exec(select(Submission)).all()
    best: dict[int, str] = {}
    for s in subs:
        if s.verdict == "PENDING":
            continue
        prev = best.get(s.problem_id)
        if prev == "AC":
            continue
        if s.verdict == "AC" or prev is None:
            best[s.problem_id] = s.verdict
    return best


@router.get("", response_class=HTMLResponse)
def list_problems(
    request: Request,
    category: Optional[str] = None,
    status: Optional[str] = None,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    rows = session.exec(select(Problem).order_by(Problem.id.desc())).all()
    verdicts = _best_verdicts(session)

    if category:
        rows = [p for p in rows if any(tag_to_category(t) == category for t in p.tags)]
    if status == "ac":
        rows = [p for p in rows if verdicts.get(p.id) == "AC"]
    elif status == "wa":
        rows = [p for p in rows if verdicts.get(p.id) and verdicts.get(p.id) != "AC"]
    elif status == "unsolved":
        rows = [p for p in rows if not verdicts.get(p.id)]

    total = len(rows)
    solved = sum(1 for p in rows if verdicts.get(p.id) == "AC")
    failed = sum(1 for p in rows if verdicts.get(p.id) and verdicts.get(p.id) != "AC")
    return templates.TemplateResponse(
        request, "problems_list.html", {
            "problems": rows,
            "verdicts": verdicts,
            "total": total,
            "solved": solved,
            "failed": failed,
            "categories": CATEGORY_NAMES,
            "cur_category": category or "",
            "cur_status": status or "",
        }
    )


@router.get("/recommend", response_model=None)
async def recommend(
    request: Request,
    session: Session = Depends(get_session),
):
    """Find best unsolved problem, or generate new one if nothing fits."""
    problem = pick_next(session)
    if problem:
        return RedirectResponse(f"/problems/{problem.id}", status_code=303)
    # No unsolved problems — generate a new one targeting weak tags
    weak = get_weak_tags(session)
    try:
        problem = await problem_gen.generate_and_save(session, weak_tags=weak)
        return RedirectResponse(f"/problems/{problem.id}", status_code=303)
    except Exception:
        return RedirectResponse("/problems", status_code=303)


@router.get("/{problem_id}", response_class=HTMLResponse)
def problem_detail(
    problem_id: int,
    request: Request,
    review: int = 0,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    problem = session.get(Problem, problem_id)
    if not problem:
        raise HTTPException(404)
    return templates.TemplateResponse(
        request, "problem_detail.html", {"p": problem, "review_mode": bool(review)}
    )


@router.post("/{problem_id}/penalty", response_class=HTMLResponse)
def apply_penalty(
    problem_id: int,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """Mark problem as 'gave up' — next generated problem keeps same difficulty."""
    problem = session.get(Problem, problem_id)
    if not problem:
        return HTMLResponse("", status_code=404)
    row = session.get(UserRating, 1)
    if row:
        row.penalty_rating = problem.difficulty_rating
        session.add(row)
        session.commit()
    return HTMLResponse("")


@router.post("/generate", response_class=HTMLResponse)
async def generate_problem(
    request: Request,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """HTMX target: returns a list-row fragment for the freshly-made problem."""
    try:
        problem = await problem_gen.generate_and_save(session)
    except problem_gen.GeneratedProblemInvalid as e:
        return HTMLResponse(
            f'<div class="text-red-600 text-sm">⚠️ 생성 실패: {e}</div>',
            status_code=400,
        )
    except Exception as e:  # noqa: BLE001
        return HTMLResponse(
            f'<div class="text-red-600 text-sm">❌ {type(e).__name__}: {e}</div>',
            status_code=500,
        )
    return templates.TemplateResponse(
        request, "partials/problem_row.html", {"p": problem}
    )
