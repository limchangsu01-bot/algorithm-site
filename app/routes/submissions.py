"""Submit code -> grade in background -> poll for verdict."""
from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlmodel import Session, select

from app.db import get_session
from app.judge.sandbox import run_submission, SandboxError
from app.models import Problem, Submission
from app.services import grading
from app.templates_env import templates

router = APIRouter(prefix="/submissions")


@router.post("", response_class=HTMLResponse)
async def submit(
    request: Request,
    background: BackgroundTasks,
    problem_id: int = Form(...),
    code: str = Form(...),
    session: Session = Depends(get_session),
) -> HTMLResponse:
    sub = Submission(problem_id=problem_id, code=code, verdict="PENDING")
    session.add(sub)
    session.commit()
    session.refresh(sub)

    background.add_task(grading.grade, sub.id)

    return templates.TemplateResponse(
        request, "partials/verdict.html", {"sub": sub}
    )


@router.post("/test", response_class=HTMLResponse)
async def custom_test(
    code: str = Form(...),
    custom_input: str = Form(...),
) -> HTMLResponse:
    """Run code with custom input. No DB save, no rating effect."""
    try:
        result = await run_submission(
            source_cpp=code,
            testcases=[{"input": custom_input, "output": ""}],
            time_limit_ms=2000,
            memory_limit_mb=256,
        )
    except SandboxError as e:
        return HTMLResponse(
            f'<div class="bg-red-50 border border-red-200 rounded-lg p-3 text-xs font-mono text-red-700">'
            f'Sandbox error: {e}</div>'
        )
    v = result.get("verdict", "RE")
    cases = result.get("cases", [])
    if v == "CE":
        err = result.get("compile_error", "")
        return HTMLResponse(
            f'<div class="bg-red-50 border border-red-200 rounded-lg p-3 text-xs">'
            f'<div class="font-bold text-red-700 mb-1">Compile Error</div>'
            f'<pre class="font-mono text-red-600 whitespace-pre-wrap">{err[:2000]}</pre></div>'
        )
    output = cases[0].get("got", cases[0].get("stderr", "")) if cases else ""
    runtime = cases[0].get("runtime_ms", 0) if cases else 0
    return HTMLResponse(
        f'<div class="bg-slate-50 border rounded-lg p-3 text-xs">'
        f'<div class="flex items-center justify-between mb-1">'
        f'<span class="font-bold">{v}</span>'
        f'<span class="text-slate-400">{runtime}ms</span></div>'
        f'<pre class="font-mono text-slate-700 whitespace-pre-wrap bg-white rounded p-2 mt-1 border">{output[:5000]}</pre></div>'
    )


@router.get("/problem/{problem_id}", response_class=HTMLResponse)
def problem_submissions(
    problem_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    """All submissions for a specific problem."""
    subs = session.exec(
        select(Submission)
        .where(Submission.problem_id == problem_id)
        .order_by(Submission.id.desc())
    ).all()
    return templates.TemplateResponse(
        request, "partials/submission_history.html", {"subs": subs}
    )


@router.get("/{submission_id}/status", response_class=HTMLResponse)
def status(
    submission_id: int,
    request: Request,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    sub = session.get(Submission, submission_id)
    if not sub:
        raise HTTPException(404)
    return templates.TemplateResponse(
        request, "partials/verdict.html", {"sub": sub}
    )
