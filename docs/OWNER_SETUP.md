# KAIRO Platform Operator and Owner Setup Guide

## 1. Executive Summary
KAIRO is an enterprise security audit and logic flaw detection platform specializing in broken object-level authorization (BOLA/IDOR), missing access controls, hardcoded credentials, and architectural vulnerability discovery. 

This document serves as the comprehensive installation, configuration, operational, and maintenance handbook for system administrators and deployment owners.

---

## 2. System Architecture & Topology
The KAIRO monorepo consists of seven decoupled packages and three runnable applications:

```
┌────────────────────────────────────────────────────────┐
│               apps/web (Next.js 16)                    │
│      React 19, TypeScript, Vanilla CSS (Port 3000)     │
└──────────────────────────┬─────────────────────────────┘
                           │ HTTP / JSON
┌──────────────────────────▼─────────────────────────────┐
│               apps/api (FastAPI)                       │
│     Async SQLAlchemy, SQLite/PostgreSQL (Port 8000)    │
└────────────┬─────────────────────────────┬─────────────┘
             │ Database                    │ Task Queue
┌────────────▼─────────────┐ ┌─────────────▼─────────────┐
│   PostgreSQL / SQLite    │ │       apps/worker         │
│   Primary Data Store     │ │  Background Scan Pipeline │
└──────────────────────────┘ └─────────────┬─────────────┘
                                           │
         ┌─────────────────────────────────┼─────────────────────────────────┐
         │                                 │                                 │
┌────────▼──────────────┐       ┌──────────▼───────────┐          ┌──────────▼───────────┐
│  packages/analysis    │       │ packages/model_client│          │   packages/tester    │
│  Tree-sitter AST &    │       │ LLM Review & Prompt  │          │ Dynamic Probe Engine │
│  Deterministic Rules  │       │ Boundary Hardening   │          │ & Safety Bounds      │
└───────────────────────┘       └──────────────────────┘          └──────────┬───────────┘
                                                                             │ gRPC / Sandbox
                                                                  ┌──────────▼───────────┐
                                                                  │     apps/runner      │
                                                                  │ Hardened Container   │
                                                                  │ Execution Daemon     │
                                                                  └──────────────────────┘
```

---

## 3. Host Prerequisites & Dependencies

### System Requirements
- **CPU**: 4+ Cores (8+ Cores recommended for concurrent dynamic testing)
- **RAM**: 8 GB minimum (16 GB recommended)
- **Disk**: 40 GB SSD storage
- **Operating System**: Linux (Ubuntu 22.04 LTS / Debian 12) or Windows 10/11 with WSL2
- **Runtimes**:
  - Python 3.11, 3.12, or 3.13
  - Node.js 20.x or 22.x
  - pnpm 9.x (`npm install -g pnpm`)
  - Docker 24+ with rootless support or gVisor (`runsc`)

---

## 4. Local Development Quickstart

### Step 1: Clone and Environment Setup
```bash
git clone https://github.com/aasif-md1/KAIRO.git
cd KAIRO

# Python Virtual Environment
python -m venv .venv

# On Linux/macOS:
source .venv/bin/activate
# On Windows PowerShell:
.venv\Scripts\Activate.ps1

# Install all internal packages in editable development mode
pip install -e packages/findings -e packages/rules -e packages/analysis -e packages/tester -e packages/reports -e packages/model_client -e apps/api -e apps/worker -e apps/runner
```

### Step 2: Install Frontend Dependencies
```bash
pnpm install
```

### Step 3: Run Infrastructure Services
For local development, start the mock GitHub OAuth server, the FastAPI backend, the worker polling daemon, and the Next.js dev server:

```bash
# Terminal 1: Mock GitHub OAuth Server (Port 8080)
python infra/mock-github/server.py

# Terminal 2: FastAPI Backend (Port 8000)
python -m uvicorn kairo_api.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 3: Background Worker Daemon
python -m kairo_worker.main

# Terminal 4: Next.js Presentation Tier (Port 3000)
pnpm --filter web dev
```

Visit `http://localhost:3000` to interact with the full KAIRO platform.

---

## 5. Production Configuration Parameters
Production variables are defined in `/etc/kairo/production.env`:

| Parameter | Type | Default | Description |
|---|---|---|---|
| `KAIRO_ENV` | String | `development` | Runtime environment (`production`, `staging`, `development`) |
| `KAIRO_DATABASE_URL` | String | `sqlite+aiosqlite:///kairo.db` | PostgreSQL connection URI for production data |
| `KAIRO_SESSION_SECRET` | String | *required* | 64-byte hex string used for signing cookies and tokens |
| `GITHUB_CLIENT_ID` | String | `mock_client_id` | OAuth Client ID from GitHub Developer portal |
| `GITHUB_CLIENT_SECRET` | String | `mock_client_secret` | OAuth Secret from GitHub Developer portal |
| `DEEPSEEK_API_KEY` | String | *optional* | API Key for primary reasoning model review |
| `ANTHROPIC_API_KEY` | String | *optional* | API Key for secondary Claude reasoning model fallback |
| `KAIRO_WORKER_CONCURRENCY` | Integer | `4` | Number of simultaneous background scans per host |
| `RUNNER_GRPC_ENDPOINT` | String | `127.0.0.1:50051` | Network location of sandboxed dynamic runner daemon |
| `RUNNER_AUTH_TOKEN` | String | *required* | Shared authentication secret for runner communication |

---

## 6. Seed Accounts & Verification
For automated testing and staging validation, seed test users and projects are provided:
- **Developer Account**: GitHub user `dev_tester` (`id: usr_seed_dev_01`)
- **Admin Account**: GitHub user `sec_admin` (`id: usr_seed_admin_01`)
- **Benchmark Projects**:
  - `seed_proj_v01`: Missing Authentication (V01) test suite
  - `seed_proj_v05`: Hardcoded Secrets & Credentials (V05)
  - `seed_proj_v08`: SQL Injection (V08)

To populate seed records locally:
```bash
python scripts/run_benchmark.py
```

---

## 7. Verification Test Suites
Validate platform integrity using the integrated test runners:

```bash
# 1. Run all monorepo unit and integration tests (47 tests)
.venv/bin/pytest -v

# 2. Run the security self-scan and log-scrubbing canary
.venv/bin/pytest tests/test_hardening_and_self_scan.py -v

# 3. Run the vulnerability benchmark (evaluates seed apps)
python scripts/run_benchmark.py

# 4. Check strict brand guardrails (zero em-dashes, zero forbidden styles)
python scripts/check_brand_rules.py

# 5. Verify Next.js production bundle build
pnpm --filter web build
```

---

## 8. Maintenance & Operations Summary
Refer to the operational runbooks in `docs/runbooks/` for detailed maintenance workflows:
- Deployments: `docs/runbooks/deploy.md`
- Backup & Restore: `docs/runbooks/backup-restore.md`
- Key Rotation: `docs/runbooks/key-rotation.md`
- Sandbox Runner Rebuilds: `docs/runbooks/rebuild-runner.md`
- Provider Outages: `docs/runbooks/provider-outage.md`
- Sandbox Escape Incidents: `docs/runbooks/sandbox-escape.md`
- Abuse Reports: `docs/runbooks/abuse-report.md`
- Erasure / Privacy: `docs/runbooks/erasure-request.md`
