# Runbook: LLM Provider Outage and Graceful Degradation

## Overview
This runbook establishes operational protocols when primary reasoning model providers (DeepSeek API or Anthropic Claude API) experience partial degradation, elevated latency, rate limits (HTTP 429), or complete outages.

## Design Philosophy: Fail-Closed Security (NFR-S2, Gate 2)
KAIRO adheres to strict fail-closed security principles:
1. Under an LLM provider outage, KAIRO **NEVER** suppresses or silently drops static security findings.
2. If the LLM review phase cannot complete due to provider failure, scans are marked as `FAILED` or completed with status `PARTIALLY_DEGRADED` with a prominent security notice: *"LLM Logic Review stage unavailable. Deterministic static engine findings preserved."*
3. Deterministic AST and rule matching (`packages/analysis`) operate completely offline and independent of external providers.

---

## 1. Automated Circuit Breakers and Fallbacks
The `kairo_model_client` library features an automatic fallback cascade:
- **Primary Provider**: DeepSeek Reasoner (`deepseek-reasoner` / `deepseek-chat`).
- **Secondary Provider**: Anthropic Claude (`claude-3-5-sonnet-20241022`).
- **Max Retries**: 3 attempts with exponential backoff (1s, 2s, 4s).
- **Circuit Breaker**: Trips open after 5 consecutive 5xx or connection timeout errors, auto-routing new scan review jobs to the secondary provider for 15 minutes.

---

## 2. Emergency Manual Failover Procedure
If DeepSeek experiences sustained downtime and you need to lock traffic immediately to Anthropic:
1. SSH into the production host.
2. Edit `/etc/kairo/production.env`:
   ```bash
   KAIRO_PRIMARY_LLM_PROVIDER=anthropic
   DEEPSEEK_CIRCUIT_OPEN=true
   ```
3. Restart worker instances:
   ```bash
   sudo systemctl restart kairo-worker
   ```
4. Check worker logs to confirm provider transition:
   ```bash
   journalctl -u kairo-worker -f | grep -E "(LLMProvider|ModelClient)"
   ```

---

## 3. Total External Outage Procedure (Offline Mode)
If both DeepSeek and Anthropic suffer concurrent upstream cloud outages:
1. Enable offline-only scanning mode in `/etc/kairo/production.env`:
   ```bash
   KAIRO_DISABLE_LLM_STAGE=true
   ```
2. Restart workers:
   ```bash
   sudo systemctl restart kairo-worker
   ```
3. In this mode:
   - Worker runs Stage 1 (Static Analysis) and Stage 3 (Dynamic Sandbox Testing).
   - Stage 2 (LLM Logic Review) is bypassed with status `SKIPPED_PROVIDER_OUTAGE`.
   - Generated reports explicitly annotate that findings reflect deterministic AST and dynamic confirmation without LLM refinement.

---

## 4. Post-Outage Recovery
1. Confirm provider operational status at `status.deepseek.com` and `status.anthropic.com`.
2. Re-enable primary provider in `/etc/kairo/production.env`:
   ```bash
   KAIRO_PRIMARY_LLM_PROVIDER=deepseek
   KAIRO_DISABLE_LLM_STAGE=false
   DEEPSEEK_CIRCUIT_OPEN=false
   ```
3. Restart workers: `sudo systemctl restart kairo-worker`.
4. Trigger verification test:
   ```bash
   .venv/bin/pytest tests/test_model_client.py -k test_fail_closed_provider_gate
   ```
