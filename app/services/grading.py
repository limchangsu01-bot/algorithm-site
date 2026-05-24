"""Background grading: sandbox -> verdict -> rating + tag stats update."""
from __future__ import annotations

import logging

from sqlmodel import Session

from app.db import _engine
from app.judge.sandbox import SandboxError, run_submission
from app.models import Problem, Submission
from app.services.rating import update_elo
from app.services.srs import update_review
from app.services.weakness import update_tag_stats

log = logging.getLogger("grading")


async def grade(submission_id: int) -> None:
    """Run the sandbox for one submission and update the DB row."""
    with Session(_engine) as session:
        sub = session.get(Submission, submission_id)
        if sub is None:
            log.warning("submission %s vanished before grading", submission_id)
            return
        problem = session.get(Problem, sub.problem_id)
        if problem is None:
            sub.verdict = "RE"
            session.add(sub)
            session.commit()
            return

        try:
            result = await run_submission(
                source_cpp=sub.code,
                testcases=problem.testcases,
                time_limit_ms=problem.time_limit_ms,
                memory_limit_mb=problem.memory_limit_mb,
            )
        except SandboxError as e:
            log.exception("sandbox failed")
            sub.verdict = "RE"
            sub.runtime_ms = None
            session.add(sub)
            session.commit()
            return

        sub.verdict = result["verdict"]
        sub.runtime_ms = result.get("runtime_ms")
        session.add(sub)
        session.commit()

        solved = sub.verdict == "AC"
        update_elo(session, problem.difficulty_rating, solved)
        update_tag_stats(session, sub.problem_id, solved)

        # M6: create/update review card
        # quality: AC first try=5, AC=4, WA/RE/TLE=1
        quality = 5 if solved else 1
        update_review(session, sub.problem_id, quality)
