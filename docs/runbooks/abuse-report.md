# Runbook: Abuse Reports, Unauthorized Scanning & Tenant Revocation

## Overview
This runbook guides operators on processing abuse notifications, unauthorized scan complaints, DMCA copyright notices, and revoking tenant access when terms of service or authorization boundaries are violated (LR-1, LR-2, Gate 0).

## Legal Requirement: Authorized Scanning Only (LR-1)
KAIRO mandates explicit user attestation of authorization before any scan executes. However, if a repository owner submits an abuse or unauthorized testing complaint, operators must act expeditiously to protect target systems.

---

## 1. Intake and Triage of Abuse Reports
Incoming abuse notices arrive at `security@kairo.security` or through host provider abuse channels.

Each report must contain:
1. Contact details of the reporting party (target system owner, security team, or legal counsel).
2. Target URL, IP address, or repository link alleged to have been scanned without authorization.
3. Timestamp and timezone of the probe traffic.
4. Source IP address or HTTP User-Agent string from the probe logs.

---

## 2. Immediate Identification of the Scan & Account
Correlate the probe metadata with KAIRO operational audit records:
```sql
SELECT s.id AS scan_id, s.project_id, s.created_at, u.id AS user_id, u.email, u.github_login, p.repo_full_name, a.terms_text, a.confirmed_at
FROM scans s
JOIN projects p ON p.id = s.project_id
JOIN users u ON u.id = s.user_id
LEFT JOIN attestations a ON a.project_id = p.id
WHERE p.repo_full_name ILIKE '%<TARGET_NAME>%'
   OR s.id IN (
       SELECT DISTINCT scan_id FROM findings WHERE title ILIKE '%<TARGET_NAME>%'
   )
ORDER BY s.created_at DESC LIMIT 5;
```

---

## 3. Containment Actions

### Step 1: Immediate Cancellation of Active Scans
If any scan is currently in flight targeting the reported system:
```bash
# Cancel scan via API
curl -X POST -H "Authorization: Bearer <ADMIN_TOKEN>" \
  https://kairo.security/api/scans/<SCAN_ID>/cancel
```

### Step 2: Suspend Offending User Account
```sql
UPDATE users 
SET is_suspended = TRUE, 
    suspension_reason = 'Abuse report received regarding unauthorized testing'
WHERE id = '<USER_ID>';
```

### Step 3: Revoke Shared Reports & Access Tokens
Invalidate any active public or unlisted share links associated with the project:
```sql
DELETE FROM share_links WHERE report_id IN (
    SELECT id FROM reports WHERE scan_id IN (
        SELECT id FROM scans WHERE project_id = '<PROJECT_ID>'
    )
);
```

---

## 4. Response Communication
Within 24 hours of receiving the report:
1. Send formal acknowledgment to the complaining party confirming scan termination, IP unlisting, and account suspension.
2. Provide the SHA-256 fingerprint of the probe traffic and confirmation that evidence files have been quarantined.
3. If the user contests the suspension, require notarized proof of system ownership before considering reinstatement.
