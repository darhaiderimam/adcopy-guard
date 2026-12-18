# AdCopy Guard

[![CI](https://github.com/darhaiderimam/adcopy-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/darhaiderimam/adcopy-guard/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Deterministic **ad copy QA** for Meta, Google, and TikTok. Catch character-limit, CTA, claim, caps, emoji, and spam issues **before** you paste into Ads Manager. No LLM — every verdict comes from [`config/rules.yaml`](config/rules.yaml).

**Verdicts:** `PASS` · `FIX` · `BLOCK`

Port **8096**, so it can run beside Template Guard on 8094.

## Features

| Check | Result |
| --- | --- |
| Character limits | Soft limit = warning (`FIX`). Hard limit = error (`BLOCK`). Per platform and field. |
| Empty required fields | Error. Meta needs primary text, headline, and CTA. Google needs headline and description. TikTok needs primary text and CTA. |
| CTA allow-list | Unknown CTA = error. Match is case-insensitive. |
| Banned claims | `guaranteed`, `miracle`, `#1`, `cure`, `risk-free`, `100% safe`, `doctors hate`, and the rest of the list = error. |
| ALL CAPS ratio | Too much shouting = warning. |
| Emoji density | Too many emojis = warning. |
| Spam / urgency | Phrases such as `act now`, `click here`, `limited time` = warning. Three or more distinct phrases = error. |

Any error → **BLOCK**. Otherwise any warning → **FIX**. Otherwise **PASS**.

## Quick start (Docker)

```bash
docker compose up --build -d
```

- UI: [http://localhost:8096](http://localhost:8096)
- API: `POST http://localhost:8096/api/check`
- Health: [http://localhost:8096/health](http://localhost:8096/health)
- OpenAPI: [http://localhost:8096/docs](http://localhost:8096/docs)

On Windows PowerShell, call `curl.exe` so the request is not rewritten as `Invoke-WebRequest`.

```bash
curl -s http://localhost:8096/health

curl -s http://localhost:8096/api/check \
  -H 'Content-Type: application/json' \
  -d @examples/meta_pass.json
```

## Local (no Docker)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest
uvicorn app.main:app --reload --port 8096
```

## API

`POST /api/check`

| Field | Required | Notes |
| --- | --- | --- |
| `platform` | yes | `meta`, `google`, or `tiktok` |
| `primary_text` | per platform | Meta and TikTok. Meta soft 125 / hard 2200. TikTok soft 80 / hard 100. |
| `headline` | per platform | Meta soft 27 / hard 40. Google 30 / 30. TikTok soft 20 / hard 40. |
| `description` | per platform | Meta soft 27 / hard 30. Google 90 / 90. |
| `cta` | per platform | Required for Meta and TikTok. Checked against the allow-list whenever it is present. |

Missing text fields are not a 422. The rules return `BLOCK` with a field-level finding. A missing `platform` is a 422.

```json
{
  "verdict": "PASS",
  "platform": "meta",
  "findings": [
    {"rule": "limits", "severity": "warning", "message": "…", "field": "headline"}
  ],
  "summary": {"errors": 0, "warnings": 1, "info": 0},
  "meta": {
    "counts": {"primary_text": 68, "headline": 17, "description": 13},
    "rules_run": 6
  }
}
```

`severity` is `info`, `warning`, or `error`.

Interactive schema: `/docs` or `/openapi.json`.

## Examples

| File | Expected verdict |
| --- | --- |
| [`examples/meta_pass.json`](examples/meta_pass.json) | `PASS` — in-limit Meta copy with an allowed CTA |
| [`examples/meta_block.json`](examples/meta_block.json) | `BLOCK` — banned claims, urgency phrases, and an unknown CTA |

## Tests

```bash
pytest
```

## Stack

- Python 3.12 / FastAPI / uvicorn (port **8096**)
- Jinja UI, pytest, GitHub Actions
- Rules config: YAML
- Docker and Vercel (`vercel.json`, FastAPI entry `app/main.py`)

## License

[MIT](LICENSE) © [darhaiderimam](https://github.com/darhaiderimam) · [HYDAR](https://hydar.co/)
