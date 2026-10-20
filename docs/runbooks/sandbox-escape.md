# Runbook: Sandbox Escape or Host Boundary Security Incident

## Overview
This runbook defines the high-severity incident response protocol for suspected or confirmed container sandbox violations, unconstrained network egress attempts, or privilege escalation during dynamic testing in `apps/runner`.

## Severity Level: P0 - Critical Security Incident
Any potential breakout from the dynamic sandbox runner constitutes an emergency condition requiring immediate suspension of scan operations and forensic preservation.

---

## 1. Automated Detection Triggers
The platform flags a sandbox anomaly when any of the following occur:
- **Egress Violation**: Host firewall (`iptables` / `nftables`) logs outbound SYN packets from the `kairo-sandbox-net` subnet to non-target addresses.
- **Syscall Alert**: gVisor (`runsc`) or Falco reports unexpected syscalls (e.g., `ptrace`, `bpf`, `sys_chroot`, raw socket creation).
- **Metadata Request**: Any HTTP connection to `169.254.169.254` or internal LAN (`10.0.0.0/8`, `192.168.0.0/16`, `172.16.0.0/12`).
- **Resource Breach**: Container exceeding assigned memory/CPU cgroups or generating >128 tasks.

---

## 2. Immediate Containment Procedure (First 5 Minutes)

### Step 1: Emergency Kill of Dynamic Runners
Immediately terminate and sever all running sandbox instances:
```bash
sudo docker kill $(sudo docker ps -q --filter "name=kairo-runner")
sudo docker network disconnect -f kairo-sandbox-net $(sudo docker ps -q --filter "name=kairo-runner")
```

### Step 2: Pause Worker Processing
Stop the queue worker to prevent spawning any new probe containers:
```bash
sudo systemctl stop kairo-worker
```

### Step 3: Block Host Network Egress
Enforce immediate kernel drop on all outbound sandbox traffic:
```bash
sudo iptables -I FORWARD 1 -s 172.28.0.0/16 -j DROP
sudo iptables -I INPUT 1 -s 172.28.0.0/16 -j DROP
```

---

## 3. Forensic Preservation (Within 30 Minutes)

### Step 1: Isolate the Triggering Scan and Repository
Identify the active scan, project, and user:
```sql
SELECT s.id, s.project_id, s.user_id, s.status, s.started_at, p.repo_full_name
FROM scans s
JOIN projects p ON p.id = s.project_id
WHERE s.stage = 'DYNAMIC_TESTING' OR s.status = 'RUNNING'
ORDER BY s.started_at DESC LIMIT 5;
```

### Step 2: Snapshot Container State and Memory
Do not delete the offending container. Snapshot its filesystem layers and memory dump:
```bash
CONTAINER_ID=$(sudo docker ps -a -q --filter "name=kairo-runner" | head -n 1)
sudo docker commit "${CONTAINER_ID}" forensic_kairo_escape_$(date +%Y%m%d)
sudo docker logs "${CONTAINER_ID}" > /var/log/kairo_incident_container.log
```

### Step 3: Archive Host Audit Logs
```bash
sudo journalctl -u docker -S -2h > /var/log/kairo_incident_docker.log
sudo journalctl -u kairo-runner -S -2h > /var/log/kairo_incident_runner.log
sudo dmesg -T > /var/log/kairo_incident_dmesg.log
```

---

## 4. Remediation & Recovery

1. **Quarantine Tenant**: Lock the project and suspend the associated GitHub user account pending investigation:
   ```sql
   UPDATE users SET is_suspended = TRUE WHERE id = '<OFFENDING_USER_ID>';
   ```
2. **Vulnerability Analysis**: Inspect extracted repository files for adversarial exploit payloads, kernel zero-days, or binary escape attempts.
3. **Patch and Harden**: Update host kernel, container runtime (`runsc` / gVisor), and Docker engine to latest security releases.
4. **Resumption Checklist**:
   - Host integrity validated via rootkit detection (`rkhunter --check`).
   - Sandbox egress iptables rules verified active.
   - Offending repository permanently purged from intake store.
   - Restart worker and runner services in fresh, rebuilt containers.
