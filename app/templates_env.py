"""Shared Jinja2 templates instance so all routers use the same env."""
import re
from pathlib import Path

import markdown as _md
from markupsafe import Markup
from fastapi.templating import Jinja2Templates

from app.tier import rating_to_tier

_LATEX_COMMANDS = {
    r"\cdot": "×", r"\times": "×", r"\le": "≤", r"\leq": "≤",
    r"\ge": "≥", r"\geq": "≥", r"\neq": "≠", r"\ne": "≠",
    r"\pm": "±", r"\infty": "∞", r"\sum": "sum", r"\prod": "prod",
    r"\sqrt": "sqrt", r"\frac": "/", r"\ldots": "...", r"\dots": "...",
    r"\leftarrow": "←", r"\rightarrow": "→", r"\Leftarrow": "⇐",
    r"\Rightarrow": "⇒",
}


def _strip_latex(text: str) -> str:
    """Remove LaTeX $...$ wrappers and replace commands with unicode."""
    text = re.sub(r'\$([^$]+)\$', r'\1', text)
    for cmd, repl in _LATEX_COMMANDS.items():
        text = text.replace(cmd, repl)
    text = text.replace("\\\\", "\n")
    text = re.sub(r'\\([a-zA-Z]+)', r'\1', text)
    return text

templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
templates.env.globals["tier"] = rating_to_tier


def _md_filter(text: str) -> Markup:
    """Strip LaTeX, then convert markdown to HTML."""
    text = _strip_latex(text)
    html = _md.markdown(
        text,
        extensions=["fenced_code", "tables", "nl2br"],
    )
    return Markup(html)


templates.env.filters["md"] = _md_filter
