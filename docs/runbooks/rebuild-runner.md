# Runbook: Rebuilding and Provisioning Isolated Runner Sandbox

## Overview
This runbook details how to provision, configure, harden, and rebuild the sandboxed test runner (`apps/runner`) responsible for executing dynamic security tests.

## Security Isolation Boundaries (TRD Section 11, Gate 3)
1. **Sandboxing Runtime**: Must execute with gVisor (`runsc`) or Firecracker microVMs.
2. **Network Egress Filtering**:
   - Zero access to public Internet.
   - Zero access to cloud metadata services (`169.254.169.254`).
   - Zero access to KAIRO internal services or production database.
   - Only point-to-point virtual bridge between runner and the target test container.
3. **Filesystem**: Read-only root filesystem with ephemeral memory-backed `/tmp` (`tmpfs`, max 512 MB).
4. **Execution Timeout**: Hard kill at 30 seconds per individual probe, 300 seconds per scan job.
5. **PID & Resource Limits**: `pids_limit=128`, `memory=1024m`, `cpus=1.0`.

---

## 1. Building the Runner Image
From the repository root on the build host:
```bash
docker build -t kairo-runner:latest -f apps/runner/Dockerfile .
```

Verify that the image builds without embedding build secrets or credentials:
```bash
docker history kairo-runner:latest
```

---

## 2. Configuring gVisor Runtime (`runsc`)
Ensure `/etc/docker/daemon.json` contains the `runsc` runtime definition:
```json
{
  "runtimes": {
    "runsc": {
      "path": "/usr/local/bin/runsc",
      "runtimeArgs": [
        "--network=sandbox"
      ]
    }
  }
}
```
Restart docker daemon if updated:
```bash
sudo systemctl restart docker
```

---

## 3. Provisioning the Runner Container
Start the runner daemon utilizing the hardened isolation flags:
```bash
docker run -d \
  --name kairo-runner-01 \
  --restart unless-stopped \
  --runtime=runsc \
  --read-only \
  --tmpfs /tmp:rw,noexec,nosuid,size=512m \
  --cap-drop=ALL \
  --security-opt=no-new-privileges:true \
  --pids-limit=128 \
  --memory=1024m \
  --cpus=1.0 \
  --network kairo-sandbox-net \
  -e RUNNER_AUTH_TOKEN="<SECURE_RUNNER_SECRET>" \
  -p 127.0.0.1:50051:50051 \
  kairo-runner:latest
```

---

## 4. Verification and Conformance Testing
Run the dynamic isolation test suite against the local runner instance:
```bash
.venv/bin/pytest tests/test_dynamic_testing.py -v
```
Verify:
1. Probe rate-limiter bounds are enforced (max 5 requests per second).
2. Probes attempting access to forbidden local IP ranges receive connection drops.
3. Container terminates clean-up safely on abort signals.

---

## 5. Routine Ephemeral Rebuild Routine
Every 7 days, recycle runner instances to purge any lingering state or memory leaks:
```bash
docker stop kairo-runner-01
docker rm kairo-runner-01
# Re-run provisioning command above
```
