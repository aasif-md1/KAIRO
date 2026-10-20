# Runbook: Data Subject Erasure Requests (GDPR / CCPA / Privacy Compliance)

## Overview
This runbook establishes strict procedures for executing Data Subject Erasure Requests ("Right to be Forgotten" under GDPR Article 17, CCPA, and global privacy frameworks) across all KAIRO operational tiers and data stores.

## Scope of Erasure
When a verified erasure request is submitted for a user (`USER_ID`) or organization, KAIRO must permanently purge or pseudonymize:
1. User account identity records (GitHub profile, email, name, avatar).
2. Project configurations, repository access tokens, and stored archives.
3. Historical scans, findings, raw HTTP probe evidence, and report documents.
4. Active and expired unlisted report share links.
5. In-flight task queues and worker staging directories.
6. Verification audit trails: Pseudonymized immutable hashes retained solely for legal compliance with LR-1 attestation evidence.

---

## 1. Request Verification
1. Confirm requester identity matches the registered GitHub user ID or verified contact email.
2. Confirm user is the sole owner of any private projects or that the organization has authorized project deletion.

---

## 2. Automated Erasure Execution

Operators invoke the privacy erasure utility via CLI:
```bash
.venv/bin/python -m kairo_api.services.privacy_service --erase-user "<USER_ID>" --reason "GDPR Article 17 Request"
```

If manual database orchestration is required:
```sql
BEGIN;

-- 1. Invalidate Share Links
DELETE FROM share_links 
WHERE report_id IN (
    SELECT r.id FROM reports r
    JOIN scans s ON s.id = r.scan_id
    WHERE s.user_id = '<USER_ID>'
);

-- 2. Delete Evidence Records
DELETE FROM evidence_records
WHERE finding_id IN (
    SELECT f.id FROM findings f
    JOIN scans s ON s.id = f.scan_id
    WHERE s.user_id = '<USER_ID>'
);

-- 3. Delete Findings
DELETE FROM findings WHERE scan_id IN (
    SELECT id FROM scans WHERE user_id = '<USER_ID>'
);

-- 4. Delete Reports
DELETE FROM reports WHERE scan_id IN (
    SELECT id FROM scans WHERE user_id = '<USER_ID>'
);

-- 5. Delete Scans
DELETE FROM scans WHERE user_id = '<USER_ID>';

-- 6. Delete Project Configurations
DELETE FROM project_configs WHERE project_id IN (
    SELECT id FROM projects WHERE owner_id = '<USER_ID>'
);

-- 7. Delete Projects
DELETE FROM projects WHERE owner_id = '<USER_ID>';

-- 8. Anonymize Attestation & Audit Records (Preserve cryptographic hashes for compliance)
UPDATE attestations 
SET terms_text = '[PURGED_UNDER_GDPR]', 
    user_id = 'purged_user'
WHERE user_id = '<USER_ID>';

UPDATE audit_events
SET user_id = 'purged_user',
    metadata_json = '{"erasure": true, "timestamp": "' || NOW()::text || '"}'
WHERE user_id = '<USER_ID>';

-- 9. Delete User Record
DELETE FROM users WHERE id = '<USER_ID>';

COMMIT;
```

---

## 3. Filesystem and Blob Storage Purge
Purge all temporary uploaded archives and sandbox probe evidence blobs for the user:
```bash
rm -rf /var/data/kairo/uploads/<USER_ID>/
rm -rf /var/data/kairo/evidence/<USER_ID>/
```

---

## 4. Confirmation Notice
Issue formal confirmation of erasure completion to the requester within the statutory 30-day window, documenting that all identifiable data and security reports have been permanently expunged.
