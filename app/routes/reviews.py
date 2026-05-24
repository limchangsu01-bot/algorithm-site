"""Review queue — shows problems due for spaced repetition."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlmodel import Session

from app.db import get_session
from app.models import Problem
from app.services.srs import get_all_cards
from app.templates_env import templates

router = APIRouter(prefix="/reviews")


@router.get("", response_class=HTMLResponse)
def review_list(request: Request, session: Session = Depends(get_session)) -> HTMLResponse:
    due, upcoming = get_all_cards(session)

    def enrich(cards):
        items = []
        for card in cards:
            problem = session.get(Problem, card.problem_id)
            if problem:
                items.append({"card": card, "problem": problem})
        return items

    return templates.TemplateResponse(
        request, "review.html", {
            "due_items": enrich(due),
            "upcoming_items": enrich(upcoming),
        }
    )
