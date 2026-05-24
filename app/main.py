"""FastAPI app entry point.

Run: uv run uvicorn app.main:app --reload
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware
from sqlmodel import Session

load_dotenv()

from app.auth import create_session_cookie, get_password, is_logged_in, logout_cookie  # noqa: E402
from app.categories import CATEGORY_COLORS, CATEGORY_NAMES, get_category_stats  # noqa: E402
from app.db import get_session, init_db  # noqa: E402
from app.llm import client as llm  # noqa: E402
from app.models import RatingHistory, UserRating  # noqa: E402
from app.routes import hints as hints_routes  # noqa: E402
from app.routes import problems as problems_routes  # noqa: E402
from app.routes import reviews as reviews_routes  # noqa: E402
from app.routes import submissions as submissions_routes  # noqa: E402
from app.services.contests import get_upcoming_contests  # noqa: E402
from app.services.weakness import get_all_tag_stats  # noqa: E402

BASE = Path(__file__).parent

from app.templates_env import templates  # noqa: E402


class AuthMiddleware(BaseHTTPMiddleware):
    OPEN_PATHS = {"/login", "/static"}

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if any(path.startswith(p) for p in self.OPEN_PATHS):
            return await call_next(request)
        if not get_password():
            return await call_next(request)
        if not is_logged_in(request):
            return RedirectResponse("/login", status_code=303)
        return await call_next(request)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Algorithm Site", lifespan=lifespan)
app.add_middleware(AuthMiddleware)
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")
app.include_router(problems_routes.router)
app.include_router(submissions_routes.router)
app.include_router(hints_routes.router)
app.include_router(reviews_routes.router)


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request) -> HTMLResponse:
    if is_logged_in(request):
        return RedirectResponse("/", status_code=303)
    return templates.TemplateResponse(request, "login.html", {"error": ""})


@app.post("/login", response_class=HTMLResponse)
async def login_submit(request: Request, password: str = Form(...)) -> HTMLResponse:
    if password == get_password():
        resp = RedirectResponse("/", status_code=303)
        return create_session_cookie(resp)
    return templates.TemplateResponse(
        request, "login.html", {"error": "비밀번호가 틀렸습니다."}
    )


@app.get("/logout")
async def logout() -> RedirectResponse:
    resp = RedirectResponse("/login", status_code=303)
    return logout_cookie(resp)


@app.get("/", response_class=HTMLResponse)
async def dashboard(
    request: Request,
    session: Session = Depends(get_session),
) -> HTMLResponse:
    row = session.get(UserRating, 1)
    rating = row.rating if row else 1200
    tag_stats = get_all_tag_stats(session)
    cat_stats = get_category_stats(tag_stats)
    from sqlmodel import select as sel
    history = session.exec(sel(RatingHistory).order_by(RatingHistory.id)).all()
    return templates.TemplateResponse(
        request, "dashboard.html", {
            "rating": rating,
            "cat_stats": cat_stats,
            "cat_names": CATEGORY_NAMES,
            "cat_colors": CATEGORY_COLORS,
            "history": history,
        }
    )


@app.get("/contests", response_class=HTMLResponse)
async def contests(request: Request) -> HTMLResponse:
    data = await get_upcoming_contests()
    return templates.TemplateResponse(
        request, "contests.html", {"contests": data}
    )
