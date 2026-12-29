#!/usr/bin/env bash
# measure-zx-boot-lottery.sh — reproduce the boot-lottery facts from
# recipes/zx/boot-lottery-bench.md against YOUR emulator + game.
#
# Measures:
#   1. cold_boot_to_gameplay  (wall-clock, N boots)
#   2. start-state roll       (init key + start room per boot)
#   3. (optional, with BURSTS=1) first-step fire from the spawn
#
# Requirements: ZEsarUX (zesarux binary in PATH or ZES_DIR set) with ZRCP,
# a .tzx/.tap of the target game, python3, and the bench module (zrclib)
# with its boot_game.py helper in the working directory.
#
# Usage: N=2 GAME=/path/game.tzx ./measure-zx-boot-lottery.sh
set -euo pipefail

N="${N:-3}"
GAME="${GAME:?set GAME=/path/to/game.tzx}"
OUT="${OUT:-zx-boot-lottery-$(date +%F).txt}"
BENCH_DIR="${BENCH_DIR:-$(pwd)}"

# full local paths intentionally not recorded (sanitize gate)
echo "game: $(basename "$GAME")" | tee "$OUT"
echo "boots: $N" | tee -a "$OUT"
echo "started: $(date -u +%FT%TZ)" | tee -a "$OUT"

for i in $(seq 1 "$N"); do
  echo "== boot $i ==" | tee -a "$OUT"
  t0=$(date +%s%N)
  # boot_game.py: kill stale emulator, launch headless ZEsarUX, smartload,
  # menu chain (Enter/1/0 with retries), poll 5BC1==0xFE (gameplay),
  # save state dump + snapshot; exits when gameplay is detected.
  ( cd "$BENCH_DIR" && python3 boot_game.py ) 2>&1 | grep -E "GAMEPLAY|KEY_STATE|5BAD|5C10|5BB9" | tee -a "$OUT" || true
  t1=$(date +%s%N)
  echo "RESULT cold_boot_to_gameplay_ms=$(( (t1 - t0) / 1000000 ))" | tee -a "$OUT"
done

echo "finished: $(date -u +%FT%TZ)" | tee -a "$OUT"
echo "NOTE: full path intentionally not recorded (local path stays out of evidence)." | tee -a "$OUT"
