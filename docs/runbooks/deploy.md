# Runbook: Production Deployment (KAIRO Platform)

## Overview
This runbook covers the standard deployment procedure for the KAIRO platform, including database migrations, API service orchestration, worker process pools, sandboxed runner daemons, and the Next.js presentation tier.

## Architecture Prerequisites
- Host: Ubuntu 22.04 LTS / Debian 12 (or managed container cluster)
- Database: PostgreSQL 16+ with SSL enabled (`kairo_prod` database)
- Object Storage / FS: POSIX filesystem or S3-compatible bucket for evidence blobs
- Node.js: v20.x or v22.x with `pnpm` v9+
- Python: v3.11+ or v3.13 with virtual environment
- Docker / Podman: Configured with rootless daemon and gVisor/runsc runtime for `apps/runner`

## Environment Configuration
Deployments read from `/etc/kairo/production.env` (permissions `0600` owned by `kairo:kairo`):

```bash
KAIRO_ENV=production
KAIRO_DATABASE_URL=postgresql+asyncpg://kairo_app:<SECURE_PASSWORD>@db-prod.internal:5432/kairo_prod
KAIRO_SESSION_SECRET=<64_BYTE_HEX_TOKEN>
GITHUB_CLIENT_ID=<PROD_CLIENT_ID>
GITHUB_CLIENT_SECRET=<PROD_CLIENT_SECRET>
GITHUB_WEBHOOK_SECRET=<PROD_WEBHOOK_SECRET>
KAIRO_WORKER_CONCURRENCY=4
RUNNER_GRPC_ENDPOINT=127.0.0.1:50051
RUNNER_AUTH_TOKEN=<SECURE_RUNNER_SECRET>
DEEPSEEK_API_KEY=<PROD_DEEPSEEK_KEY>
ANTHROPIC_API_KEY=<PROD_ANTHROPIC_KEY>
KAIRO_PUBLIC_URL=https://kairo.security
```

## Step-by-Step Deployment Procedure

### 1. Pre-Deployment Validation & Backup
Before pulling new releases, capture a live database backup snapshot:
```bash
pg_dump -Fc -h db-prod.internal -U kairo_app kairo_prod > /var/backups/kairo/kairo_pre_deploy_$(date +%Y%m%d_%H%M%S).dump
```

### 2. Code Pull and Workspace Setup
```bash
cd /opt/kairo
git fetch origin main
git checkout tags/v1.0.0

# Update Python dependencies
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -e packages/findings -e packages/rules -e packages/analysis -e packages/tester -e packages/reports -e packages/model_client -e apps/api -e apps/worker -e apps/runner

# Build Web Frontend
pnpm install --frozen-lockfile
pnpm --filter web build
```

### 3. Database Migration
Apply schema updates safely within a transaction:
```bash
.venv/bin/python -m kairo_api.database migrate
```

### 4. Rolling Service Restart
Restart worker and runner processes first, followed by zero-downtime API reloads:
```bash
sudo systemctl restart kairo-runner
sudo systemctl restart kairo-worker
sudo systemctl reload kairo-api
sudo systemctl restart kairo-web
```

### 5. Post-Deployment Smoke Test
Verify health endpoints return `status: ok` and database connection is responsive:
```bash
curl -f https://kairo.security/api/health
curl -f http://127.0.0.1:8000/health
```

## Rollback Procedure
If any health check fails or elevated 5xx error rates occur:
1. Revert Git tag: `git checkout <previous_tag>`
2. Restore database if migrations were destructive:
   ```bash
   pg_restore -h db-prod.internal -U kairo_app -d kairo_prod --clean /var/backups/kairo/kairo_pre_deploy_*.dump
   ```
3. Restart services:
   ```bash
   sudo systemctl restart kairo-runner kairo-worker kairo-api kairo-web
   ```
