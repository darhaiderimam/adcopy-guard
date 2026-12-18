from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app import __version__
from app.checker import AdCopyChecker
from app.models import CheckRequest, CheckResponse, CheckResult

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
templates = Jinja2Templates(directory=str(ROOT / "templates"))
checker = AdCopyChecker.from_config_file()

app = FastAPI(
    title="AdCopy Guard",
    description=(
        "Ad copy QA for Meta, Google, and TikTok — character limits, "
        "CTA allow-list, banned claims, caps/emoji/spam flags. "
        "PASS / FIX / BLOCK."
    ),
    version=__version__,
    contact={"name": "darhaiderimam", "url": "https://github.com/darhaiderimam/adcopy-guard"},
    license_info={"name": "MIT"},
)

_static = REPO_ROOT / "static"
if _static.is_dir():
    app.mount("/static", StaticFiles(directory=str(_static)), name="static")


def _empty_form() -> dict[str, str]:
    sample = _load_examples().get("meta_pass") or {}
    return {
        "platform": str(sample.get("platform") or "meta"),
        "primary_text": str(sample.get("primary_text") or ""),
        "headline": str(sample.get("headline") or ""),
        "description": str(sample.get("description") or ""),
        "cta": str(sample.get("cta") or ""),
    }


def _load_examples() -> dict[str, Any]:
    examples_dir = REPO_ROOT / "examples"
    loaded: dict[str, Any] = {}
    if not examples_dir.is_dir():
        return loaded
    for path in sorted(examples_dir.glob("*.json")):
        loaded[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    return loaded


def _ui_rules() -> dict[str, Any]:
    return {
        "limits": checker.config.get("limits") or {},
        "ctas": checker.config.get("ctas") or {},
        "required_fields": checker.config.get("required_fields") or {},
    }


def _dump(payload: Any) -> str:
    return json.dumps(payload).replace("<", "\\u003c")


def _page(form: dict[str, str], result: Optional[CheckResult]) -> dict[str, Any]:
    rules = _ui_rules()
    examples = _load_examples()
    return {
        "form": form,
        "result": result.to_dict() if result else None,
        "rules": rules,
        "rules_json": _dump(rules),
        "examples": examples,
        "examples_json": _dump(examples),
    }


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
async def home_get(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "home.html",
        _page(_empty_form(), None),
    )


@app.post("/", response_class=HTMLResponse, include_in_schema=False)
async def home_post(
    request: Request,
    platform: str = Form("meta"),
    primary_text: str = Form(""),
    headline: str = Form(""),
    description: str = Form(""),
    cta: str = Form(""),
) -> HTMLResponse:
    form = {
        "platform": platform.strip().lower() or "meta",
        "primary_text": primary_text,
        "headline": headline,
        "description": description,
        "cta": cta,
    }
    payload: dict[str, Any] = {
        "platform": form["platform"],
        "primary_text": form["primary_text"] or None,
        "headline": form["headline"] or None,
        "description": form["description"] or None,
        "cta": form["cta"] or None,
    }
    result = checker.check_payload(payload)
    return templates.TemplateResponse(
        request,
        "home.html",
        _page(form, result),
    )


@app.post("/api/check", response_model=CheckResponse, tags=["Checker"])
async def api_check(body: CheckRequest) -> JSONResponse:
    result = checker.check_payload(body.model_dump())
    return JSONResponse(content=result.to_dict())


@app.get("/health", tags=["Meta"])
async def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@app.exception_handler(ValidationError)
async def validation_exception_handler(
    _request: Request, exc: ValidationError
) -> JSONResponse:
    return JSONResponse(status_code=422, content={"error": str(exc)})
