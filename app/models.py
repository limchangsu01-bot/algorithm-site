"""All persistent data models live here.

SQLModel = SQLAlchemy table + Pydantic validator in one class.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlmodel import JSON, Column, Field, SQLModel


class Problem(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str
    statement_md: str
    tags: list[str] = Field(sa_column=Column(JSON))
    difficulty_rating: int  # Codeforces-like; ~800 easy, ~2500 hard
    time_limit_ms: int = 2000
    memory_limit_mb: int = 256
    input_format: str
    output_format: str
    testcases: list[dict] = Field(sa_column=Column(JSON))  # [{"input": "...", "output": "..."}]
    model_solution: str  # C++ reference solution
    source: str = "ai_generated"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Submission(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    problem_id: int = Field(foreign_key="problem.id")
    code: str
    verdict: str  # AC | WA | TLE | MLE | RE | CE | PENDING
    runtime_ms: int | None = None
    memory_kb: int | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class UserRating(SQLModel, table=True):
    """Single-user table — always row id=1."""
    id: int | None = Field(default=1, primary_key=True)
    rating: int = 1200
    penalty_rating: int | None = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class RatingHistory(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    rating: int
    problem_id: int | None = None
    verdict: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TagStats(SQLModel, table=True):
    tag: str = Field(primary_key=True)
    attempted: int = 0
    solved: int = 0
    last_10_results: list[bool] = Field(default_factory=list, sa_column=Column(JSON))


class ReviewCard(SQLModel, table=True):
    problem_id: int = Field(primary_key=True, foreign_key="problem.id")
    ease: float = 2.5  # SM-2 ease factor
    interval_days: int = 0
    repetitions: int = 0
    due_date: datetime = Field(default_factory=datetime.utcnow)


class HintProgress(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    problem_id: int = Field(foreign_key="problem.id")
    tier: int  # 1=관찰, 2=접근, 3=핵심 아이디어
    hint_text: str = ""
    opened_at: datetime = Field(default_factory=datetime.utcnow)


class Editorial(SQLModel, table=True):
    problem_id: int = Field(primary_key=True, foreign_key="problem.id")
    content_md: str
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class Note(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    problem_id: int = Field(foreign_key="problem.id")
    user_text: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
