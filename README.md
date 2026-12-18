# AdCopy Guard

[![CI](https://github.com/darhaiderimam/adcopy-guard/actions/workflows/ci.yml/badge.svg)](https://github.com/darhaiderimam/adcopy-guard/actions/workflows/ci.yml)
![Next.js](https://img.shields.io/badge/Next.js-14-black?logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178c6?logo=typescript&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ed?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)
[![Live Demo](https://img.shields.io/badge/Live_Demo-Vercel-black?logo=vercel&logoColor=white)](https://adcopy-guard.vercel.app/)

Deterministic ad copy QA for **Meta**, **Google**, and **TikTok** before you paste into Ads Manager. Returns **PASS / FIX / BLOCK** with field-level findings. No LLM — rules only.

## Live demo

**https://adcopy-guard.vercel.app/**

![AdCopy Guard screenshot](docs/screenshot.png)

## Features

- Platform character limits (soft warning / hard block)
- CTA allow-lists per platform
- Banned / misleading claims
- ALL CAPS ratio and emoji density warnings
- Urgency / spam phrase flags
- Editable rules in `config/rules.json`
- Vitest + GitHub Actions CI

## Quick start

```bash
git clone https://github.com/darhaiderimam/adcopy-guard.git
cd adcopy-guard
npm install
npm run dev
```

Open **http://localhost:8096**

Docker:

```bash
docker compose up --build
```

## API

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/check` | Check ad copy |
| GET | `/api/health` | Health |
| GET | `/api/rules` | Current rules config |

```bash
curl -s -X POST http://localhost:8096/api/check \
  -H "Content-Type: application/json" \
  -d @examples/meta_pass.json
```

## Verdict

| Verdict | Meaning |
|---|---|
| **PASS** | No findings |
| **FIX** | Warnings only (soft limits, caps, emoji, mild spam) |
| **BLOCK** | Errors (hard limits, bad CTA, banned claims, extreme spam) |

## License

MIT · [@darhaiderimam](https://github.com/darhaiderimam)
