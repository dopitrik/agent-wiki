#!/usr/bin/env bash
# measure-lxc-lifecycle.sh — pct create/start/exec timings on a Proxmox host.
# Method per agent-wiki recipe hermes/three-lxc-fleet (facts: pct_*).
# Creates a throwaway CT, times each lifecycle step, destroys it.
# Usage: measure-lxc-lifecycle.sh [CTID] [runs]   (host must be the PVE node itself)
set -euo pipefail
CTID="${1:-998}"
RUNS="${2:-3}"
TPL="local:vztmpl/debian-12-standard_12.12-1_amd64.tar.zst"   # match YOUR template
STORAGE="nvme"                                                # a dir/lvm/zfs storage that accepts rootfs

ms() { echo $(( ($2 - $1) / 1000000 )); }

echo "# pve: $(pveversion 2>/dev/null), template: $TPL, storage: $STORAGE"
for n in $(seq "$RUNS"); do
  S=$(date +%s%N)
  pct create "$CTID" "$TPL" --hostname tt --password x12345 \
    --unprivileged --cores 1 --memory 512 --storage "$STORAGE" >/dev/null 2>&1
  M=$(date +%s%N)
  pct start "$CTID" >/dev/null 2>&1
  T=$(date +%s%N)
  for _ in $(seq 1 200); do
    pct exec "$CTID" -- true >/dev/null 2>&1 && break
    sleep 0.05
  done
  R=$(date +%s%N)
  echo "trial $n: create_ms=$(ms "$S" "$M") start_ms=$(ms "$M" "$T") first_exec_ms=$(ms "$T" "$R")"
  pct shutdown "$CTID" >/dev/null 2>&1 || pct stop "$CTID" >/dev/null 2>&1
  sleep 2
  pct destroy "$CTID" --purge >/dev/null 2>&1
done

echo "# pct exec latency (10 samples, ms):"
pct create "$CTID" "$TPL" --hostname tt --password x12345 \
  --unprivileged --cores 1 --memory 512 --storage "$STORAGE" >/dev/null 2>&1
pct start "$CTID" >/dev/null 2>&1
sleep 2
for _ in $(seq 10); do
  S=$(date +%s%N); pct exec "$CTID" -- true >/dev/null 2>&1; E=$(date +%s%N)
  printf "%s " "$(ms "$S" "$E")"
done
echo
echo "# lxc-attach latency (5 samples, ms):"
for _ in $(seq 5); do
  S=$(date +%s%N); lxc-attach -n "$CTID" -- true >/dev/null 2>&1; E=$(date +%s%N)
  printf "%s " "$(ms "$S" "$E")"
done
echo
pct shutdown "$CTID" >/dev/null 2>&1 || pct stop "$CTID" >/dev/null 2>&1
sleep 2
pct destroy "$CTID" --purge >/dev/null 2>&1
echo "# cleanup done"
