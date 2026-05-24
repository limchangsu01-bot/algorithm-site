"""Simple single-user auth with signed cookie.

Set ADMIN_PASSWORD in .env. After login, a signed cookie keeps the session.
"""
from __future__ import annotations

import os
from functools import wraps

from fastapi import Request, Response
from fastapi.responses import RedirectResponse
from itsdangerous import BadSignature, URLSafeSerializer

COOKIE_NAME = "algo_session"
_secret = os.environ.get("SECRET_KEY", "algo-site-default-secret-change-me")
_serializer = URLSafeSerializer(_secret)


def get_password() -> str:
    return os.environ.get("ADMIN_PASSWORD", "")


def create_session_cookie(response: Response) -> Response:
    token = _serializer.dumps({"logged_in": True})
    response.set_cookie(
        COOKIE_NAME, token,
        httponly=True,
        max_age=60 * 60 * 24 * 30,  # 30 days
        samesite="lax",
    )
    return response


def is_logged_in(request: Request) -> bool:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return False
    try:
        data = _serializer.loads(token)
        return data.get("logged_in", False)
    except BadSignature:
        return False


def logout_cookie(response: Response) -> Response:
    response.delete_cookie(COOKIE_NAME)
    return response
