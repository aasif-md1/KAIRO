# Runbook: Backup and Disaster Recovery

## Overview
This runbook establishes backup routines, automated snapshots, retention schedules, and disaster recovery procedures for KAIRO production data stores.

## Data Assets
1. **PostgreSQL Database (`kairo_prod`)**: User accounts, organizations, projects, scans, findings, evidence metadata, audit logs, attestation receipts, share links.
2. **Evidence Storage (`/var/data/kairo/evidence/`)**: Raw HTTP response captures, redacted screenshots, log extracts.
3. **Repository Working Archives (`/var/data/kairo/archives/`)**: Temporary ephemeral storage cleared after scan completion (no long-term backup needed).

## Backup Schedule
- **Full Database Snapshots**: Nightly at 02:00 UTC using `pg_dump` with gzip compression.
- **WAL Archiving**: Continuous Write-Ahead Log streaming to S3/Cloud Storage for Point-In-Time Recovery (PITR) up to 30 days.
- **Evidence Storage**: Daily incremental sync using `rsync` or encrypted object storage replication.
- **Retention Policy**:
  - Daily backups: Retained 14 days
  - Weekly backups: Retained 8 weeks
  - Monthly backups: Retained 12 months

## Execution: Manual Backup
To trigger an immediate ad-hoc backup before maintenance:
```bash
BACKUP_DIR="/var/backups/kairo"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="${BACKUP_DIR}/kairo_backup_${TIMESTAMP}.pgcustom"

mkdir -p "${BACKUP_DIR}"
pg_dump -Fc -h localhost -U kairo_app -d kairo_prod -f "${BACKUP_FILE}"
gzip -t "${BACKUP_FILE}" && echo "Backup verified: ${BACKUP_FILE}"
```

## Restoration Procedure

### 1. Stopping Application Workers
To prevent concurrent writes during restore:
```bash
sudo systemctl stop kairo-worker kairo-api
```

### 2. Restoring Database Snapshot
```bash
TARGET_BACKUP="/var/backups/kairo/kairo_backup_20261019_020000.pgcustom"

# Drop existing connections and restore
dropdb -h localhost -U postgres --if-exists kairo_prod
createdb -h localhost -U postgres -O kairo_app kairo_prod

pg_restore -h localhost -U postgres -d kairo_prod \
  --verbose --clean --no-acl --no-owner "${TARGET_BACKUP}"
```

### 3. Point-In-Time Recovery (PITR)
If recovering to a specific timestamp after accidental data modification:
1. Place `recovery.signal` in PostgreSQL data directory.
2. Set target time in `postgresql.conf`:
   ```ini
   restore_command = 'cp /var/data/kairo/wal_archive/%f %p'
   recovery_target_time = '2026-10-19 14:30:00 UTC'
   recovery_target_action = 'promote'
   ```
3. Restart PostgreSQL service and verify logs confirm promotion.

### 4. Verification and Service Resumption
1. Run diagnostic query:
   ```bash
   psql -h localhost -U kairo_app -d kairo_prod -c "SELECT count(*) FROM scans; SELECT count(*) FROM findings;"
   ```
2. Start services:
   ```bash
   sudo systemctl start kairo-api kairo-worker
   ```
3. Verify `/api/health` reports status `ok`.
