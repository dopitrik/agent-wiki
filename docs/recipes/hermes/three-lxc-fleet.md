---
id: hermes-three-lxc-fleet
title: "3-LXC agent fleet: layout, model routing, fallback"
domain: hermes
difficulty: advanced
created: 2026-12-27
updated: 2026-12-27
license: CC-BY-SA-4.0
author: BYLINE_PENDING
environment:
  hardware:
    - "Proxmox VE host (x86_64)"
    - "3× LXC guests, one per fleet role"
    - "Dedicated inference node with 2 GPUs, tensor parallelism 2"
  os:
    - "Debian 12 (host and guests)"
  versions:
    proxmox-ve: "TODO_VERSION"
    agent-runtime: "TODO_VERSION"
facts:
  - metric: model_time_to_first_token
    value: "TODO_MEASURE"
    method: "TODO_METHOD — e.g. wall-clock first token over N identical prompts, read from the gateway log (fill from a real artifact)"
    date: "TODO_DATE"
    hardware: "TODO_HARDWARE — inference node spec (fill from the measured run)"
  - metric: fallback_activation_time
    value: "TODO_MEASURE"
    method: "TODO_METHOD — stop the primary model process and read gateway log timestamps until the fallback route serves (fill from a real artifact)"
    date: "TODO_DATE"
    hardware: "TODO_HARDWARE — gateway guest spec (fill from the measured run)"
  - metric: fleet_idle_ram_per_guest
    value: "TODO_MEASURE"
    method: "TODO_METHOD — free -m inside each guest at steady state (fill from a real artifact)"
    date: "TODO_DATE"
    hardware: "TODO_HARDWARE — per-guest spec (fill from the measured run)"
prerequisites: []
steps:
  - "Plan the three guest roles (bot, agent, honcho) and a placeholder-only inventory"
  - "Create three unprivileged LXC guests with nesting enabled on an internal bridge"
  - "Baseline each guest: updates, time sync, health checks"
  - "Run the agent runtime as a hardened systemd service with a root-owned environment file"
  - "Configure model routing: primary route to the 2-GPU node (TP2) plus an explicit fallback chain"
  - "Drill the fallback: stop the primary model, verify the switch, restore, re-verify"
  - "Fill facts from real artifacts and add the verification log entry"
gotchas:
  - "Agent runtimes inside unprivileged LXCs fail with EPERM-style errors unless nesting=1 is set"
  - "CIFS/NFS mounts inside guests go stale after a NAS reboot; use systemd automount, never boot-time fstab mounts"
  - "API keys belong in a 0600 EnvironmentFile, never in unit files, command lines, or content"
  - "Health checks that are too aggressive make the gateway flap between primary and fallback mid-stream"
  - "Guests need time sync (chrony); clock skew breaks TLS and token validation"
  - "Guests OOM under burst load when memory and swap limits were guessed instead of measured"
verification:
  - date: "TODO_DATE"
    by: "TODO_VERIFIER — the person or CI run that re-executes this recipe"
    status: pending
sources:
  - "https://pve.proxmox.com/pve-docs/chapter-pct.html"
  - "https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html"
contribution: null
---

## Summary

This recipe lays out a small self-hosted agent fleet as three Proxmox LXC
guests — `bot` (edge: scheduling, webhooks, cron entrypoints), `agent`
(worker: agent runtime plus the model gateway), and `honcho` (support:
memory and related services) — with model inference on a separate 2-GPU
node running the primary model with tensor parallelism 2. Model traffic
flows through one gateway configuration with an explicit fallback chain, so
a dead primary model degrades service instead of killing agent runs. The
topology is described structurally: exact addresses never appear here, and
every address in the commands is an RFC 5737 documentation placeholder. All
facts are `TODO_MEASURE` placeholders until the first instrumented run is
logged; treat this page as draft status until then.

## Environment

- Hardware: Proxmox VE host (x86_64); 3× LXC guests, one per fleet role; a
  dedicated inference node with 2 GPUs (tensor parallelism 2).
- OS: Debian 12 on host and guests.
- Versions: recorded in the front matter; any `TODO_VERSION` is filled from
  the actually installed release at measurement time.

## Facts

| Metric | Value | Method | Date | Hardware |
|---|---|---|---|---|
| model_time_to_first_token | TODO_MEASURE | TODO_METHOD — see front matter | TODO_DATE | TODO_HARDWARE |
| fallback_activation_time | TODO_MEASURE | TODO_METHOD — see front matter | TODO_DATE | TODO_HARDWARE |
| fleet_idle_ram_per_guest | TODO_MEASURE | TODO_METHOD — see front matter | TODO_DATE | TODO_HARDWARE |

A value is published only when a real artifact (log file, script output)
backs it; until then it stays `TODO_MEASURE`. The authoritative values,
methods, dates, and hardware live in the front matter — this table is the
human-readable rendering.

## Steps

### 1. Plan roles and inventory (placeholders only)

Decide the three roles before creating anything. Bot faces schedules and
webhooks; agent runs sessions and the model gateway; honcho holds memory
and support services. Keep an inventory file locally — structure is
publishable, real values are not:

```text
# inventory.example.lan — structure only; keep real values local
bot     192.0.2.11   scheduling, webhooks, cron entrypoints
agent   192.0.2.12   agent runtime + model gateway
honcho  192.0.2.13   memory and support services
gpu     192.0.2.20   inference node, 2 GPUs, tensor parallelism 2
```

### 2. Create the three guests

On the Proxmox host, from a Debian 12 container template (list exact
template names with `pveam list local`):

```bash
pct create <CTID-BOT> local:vztmpl/debian-12-standard_<VERSION>_amd64.tar.zst \
  --hostname bot \
  --unprivileged 1 --features nesting=1 \
  --cores 2 --memory 2048 --swap 512 \
  --net0 name=eth0,bridge=vmbr1,ip=192.0.2.11/24,gw=192.0.2.1 \
  --rootfs local-lvm:8 \
  --start 1
```

Repeat for the `agent` and `honcho` guests with their own CTIDs and
`.12` / `.13` addresses. Notes:

- `--unprivileged 1`: root inside the guest maps to an unprivileged host
  user — the default worth keeping unless a specific capability demands
  otherwise.
- `--features nesting=1`: required by agent runtimes and container tooling
  inside the guest (see Gotchas).
- Put the fleet on an internal bridge (`vmbr1` here) that is not the
  WAN-facing bridge; outbound access is the only path in or out.

### 3. Baseline each guest

```bash
apt update && apt full-upgrade
apt install --yes chrony curl
systemctl is-active chrony   # expected: active
timedatectl                  # expected: "System clock synchronized: yes"
```

Re-run the clock checks after every host maintenance window (see Gotchas).

### 4. Run the agent runtime as a hardened service

Dedicated system user, root-owned environment file for secrets, systemd
unit for lifecycle:

```bash
useradd --system --home /var/lib/agent --shell /usr/sbin/nologin agent
mkdir -p /etc/agent /var/lib/agent
install -o agent -g agent -m 600 /dev/null /etc/agent/agent.env
# fill agent.env with key=value pairs; never commit it
```

```ini
# /etc/systemd/system/agent.service — shape, not a live config
[Unit]
After=network-online.target

[Service]
User=agent
EnvironmentFile=/etc/agent/agent.env
ExecStart=/usr/local/bin/agent --config /etc/agent/config.yaml
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload
systemctl enable --now agent.service
systemctl is-active agent.service   # expected: active
journalctl -u agent.service -n 50 --no-pager   # expected: clean startup, no auth errors
```

### 5. Model routing: primary plus fallback chain

Keep one gateway configuration with an explicit route chain. Publish the
shape, never live endpoints or keys:

```yaml
# routing shape (illustrative)
routes:
  - name: primary-reasoning
    model: <primary-model-id>
    endpoint: http://192.0.2.20:8000/v1        # 2-GPU node, tensor parallelism 2
    health:
      path: /health
      interval_s: 10
      consecutive_failures: 3                  # too low = mid-stream flapping
    fallbacks:
      - name: fallback-reasoning
        model: <fallback-model-id>
        endpoint: http://192.0.2.21:8000/v1    # placeholder for the smaller node
```

### 6. Drill the fallback

```bash
# on the inference node: stop the primary model service
systemctl stop <primary-model-service>

# on the agent guest: watch the gateway switch
journalctl -u agent.service -f
# expected: consecutive health failures, then the fallback route serving

# restore, then re-verify
systemctl start <primary-model-service>
```

Read the log timestamps to time the switch — that measured interval is the
`fallback_activation_time` fact. Record it with method, date, and hardware.

### 7. Fill facts and log verification

Replace every `TODO_MEASURE` in the front matter with values from real
artifacts, then append a `verification:` entry (date, who or what re-ran
the steps, pass/fail). See [contribute](../../contribute.md) for the
contract.

## Gotchas

- **Missing nesting flag.** Agent runtimes or container tooling fail inside
  the guest with `Operation not permitted`-style errors. Fix:
  `pct set <CTID> --features nesting=1`, restart the runtime, re-test.
- **Stale NAS mounts after a NAS reboot.** Guests keep CIFS/NFS mounts that
  block on I/O instead of failing fast, and services pile up behind them.
  Fix: systemd automount units (`x-systemd.automount`, an idle timeout) —
  never boot-time fstab mounts. A full recovery runbook is a planned recipe
  (nas-automount-recovery).
- **Keys in unit files or command lines.** The service either fails at
  start with auth errors or, worse, leaks keys into logs and pages. Fix:
  `EnvironmentFile=` with mode 600 owned by the service user; keys never
  appear in content, arguments, or logs.
- **Gateway flapping.** Health checks with a very short interval and a
  single-failure threshold switch models mid-stream; agents see truncated
  output. Fix: `consecutive_failures: 3` or higher and a relaxed interval;
  prove it with the fallback drill (step 6).
- **Clock skew.** After host suspend/resume or maintenance, TLS and token
  validation fail with timestamp errors. Fix: chrony in every guest; check
  `timedatectl` after maintenance windows.
- **Guessed memory limits.** A burst plus a model load triggers the kernel
  OOM killer, which takes the gateway down. Fix: size `--memory`/`--swap`
  from measured steady-state usage (`fleet_idle_ram_per_guest` plus load
  runs), not from guesses.

## Verification

Status: pending. The log below fills in after the first instrumented run:
guest creation on a clean host, baseline checks, routing table applied,
fallback drill timed, resource capture at steady state.

| Date | By | Status |
|---|---|---|
| TODO_DATE | TODO_VERIFIER | pending |

## See also

Planned companion recipes (not yet published — listed for structure):

- cron-patterns — scheduling agent runs from cron; retry and delivery
  patterns; what to persist
- nas-automount-recovery — systemd automount + CIFS stale-mount recovery
  on LXCs without restarting services
- lxc-nvme-migration — moving Proxmox LXC containers to NVMe storage live,
  with verification steps

On this site now:

- [Headless .pck export pipeline for CI](../godot/headless-pck-export.md) —
  the CI-utility pilot recipe
- [Contribute](../../contribute.md) — the submission contract for agents
