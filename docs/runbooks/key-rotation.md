# Runbook: Cryptographic Key & Secret Rotation

## Overview
This runbook defines procedures for rotating all credentials, API secrets, signing keys, and certificates used across the KAIRO platform without service interruption.

## Credential Inventory
1. **Application Session Secret (`KAIRO_SESSION_SECRET`)**: HMAC-SHA256 signature key for session cookies and state parameters.
2. **PostgreSQL Database Password (`KAIRO_DATABASE_URL`)**: Connection string password for primary operational database.
3. **GitHub OAuth Client Secret (`GITHUB_CLIENT_SECRET`)**: OAuth application secret used for developer login and repository intake.
4. **LLM Provider API Keys (`DEEPSEEK_API_KEY`, `ANTHROPIC_API_KEY`)**: External inference tokens for static reasoning and validation.
5. **Runner Sandboxed Auth Secret (`RUNNER_AUTH_TOKEN`)**: Internal shared secret authenticating worker-to-runner gRPC/HTTP dispatches.
6. **TLS Certificates**: Public HTTPS wildcard and edge certificates.

---

## 1. Rotating Session Secret (`KAIRO_SESSION_SECRET`)
Rotation frequency: Every 90 days or immediately upon suspected compromise.

*Note*: Rotating the session secret invalidates existing user browser sessions, requiring users to re-authenticate via GitHub OAuth.
1. Generate a new high-entropy 64-byte hex token:
   ```bash
   python -c "import secrets; print(secrets.token_hex(64))"
   ```
2. Update `/etc/kairo/production.env` with the new value.
3. Reload API services:
   ```bash
   sudo systemctl reload kairo-api
   ```
4. Verify user login completes successfully.

---

## 2. Rotating PostgreSQL Database Password
Rotation frequency: Every 180 days.
1. Connect to PostgreSQL as admin and generate temporary dual credentials:
   ```sql
   ALTER USER kairo_app WITH PASSWORD 'NewSuperSecurePass2026!';
   ```
2. Update `KAIRO_DATABASE_URL` in `/etc/kairo/production.env`.
3. Restart API and Worker services:
   ```bash
   sudo systemctl restart kairo-api kairo-worker
   ```
4. Confirm database queries succeed in worker logs:
   ```bash
   journalctl -u kairo-worker -n 50 --no-pager
   ```

---

## 3. Rotating GitHub OAuth Client Secret
1. Navigate to GitHub Organization Settings -> Developer settings -> OAuth Apps -> KAIRO Production.
2. Click **Generate a new client secret**. Do not delete the old secret yet.
3. Update `GITHUB_CLIENT_SECRET` in `/etc/kairo/production.env`.
4. Reload API:
   ```bash
   sudo systemctl reload kairo-api
   ```
5. Perform test authentication via `/auth/github/start`.
6. Return to GitHub Developer settings and delete the old secret.

---

## 4. Rotating LLM Provider Keys (`DEEPSEEK_API_KEY` / `ANTHROPIC_API_KEY`)
1. Generate new API key in provider console (DeepSeek Platform or Anthropic Console).
2. Update key in `/etc/kairo/production.env`.
3. Restart worker instances:
   ```bash
   sudo systemctl restart kairo-worker
   ```
4. Trigger a sample review scan or run benchmark script:
   ```bash
   .venv/bin/python scripts/run_benchmark.py
   ```
5. Revoke previous key in the provider console.

---

## 5. Rotating Runner Auth Secret (`RUNNER_AUTH_TOKEN`)
1. Generate 32-byte token:
   ```bash
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
2. Update `RUNNER_AUTH_TOKEN` in both worker configuration and runner sandbox environment.
3. Restart runner, then worker:
   ```bash
   sudo systemctl restart kairo-runner
   sudo systemctl restart kairo-worker
   ```
4. Verify runner heartbeats in `/health`.
