from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
ROOT = Path(__file__).resolve().parents[1]


def _load(name: str) -> dict:
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


def test_health() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == "1.0.0"


def test_api_check_pass() -> None:
    response = client.post("/api/check", json=_load("meta_pass.json"))
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] == "PASS"
    assert data["platform"] == "meta"
    assert data["summary"]["errors"] == 0
    assert data["meta"]["rules_run"] == 6
    assert "primary_text" in data["meta"]["counts"]


def test_api_check_block() -> None:
    response = client.post("/api/check", json=_load("meta_block.json"))
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] == "BLOCK"
    assert data["summary"]["errors"] >= 1
    assert {"rule", "severity", "message", "field"} <= set(data["findings"][0])


def test_empty_copy_blocks_via_rules() -> None:
    response = client.post("/api/check", json={"platform": "meta"})
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] == "BLOCK"
    assert data["summary"]["errors"] >= 1


def test_missing_platform_is_422() -> None:
    response = client.post("/api/check", json={})
    assert response.status_code == 422


def test_ui_get() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert b"AdCopy Guard" in response.content
    assert b"HYDAR" in response.content


def test_ui_post_pass_and_empty() -> None:
    sample = _load("meta_pass.json")
    passed = client.post("/", data=sample)
    assert passed.status_code == 200
    assert b'class="verdict-label">PASS' in passed.content

    blocked = client.post(
        "/",
        data={
            "platform": "meta",
            "primary_text": "",
            "headline": "",
            "description": "",
            "cta": "",
        },
    )
    assert blocked.status_code == 200
    assert b'class="verdict-label">BLOCK' in blocked.content


def test_favicon() -> None:
    response = client.get("/static/favicon.svg")
    assert response.status_code == 200
    assert b"#0d7a5f" in response.content
    assert b">A<" in response.content
