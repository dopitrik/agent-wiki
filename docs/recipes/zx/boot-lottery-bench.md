---
id: zx-boot-lottery-bench
title: "Scripted-emulator boot-lottery bench: measuring randomized start states"
domain: zx
difficulty: advanced
created: 2026-12-29
updated: 2026-12-29
license: CC-BY-SA-4.0
author: Dopitrik
environment:
  hardware:
    - "Measured on: Intel i3-N305 mini-PC, LXC guest with 6 vCPU / 8 GB RAM"
  os:
    - "Debian 12"
  versions:
    zesarux: "13.0 (headless, ZRCP remote protocol on TCP 10001)"
    python: "3.11 with the bench zrclib module (~200 lines)"
facts:
  - metric: cold_boot_to_gameplay
    value: "~265 s best case; 392-479 s when the boot script needs retry rounds (measured 265 s across 21 runs; reproduction run measured 392 s and 479 s with 4 and 6 menu-retry rounds)"
    method: "wall-clock around the boot script (smartload + menu chain Enter/1/0 with retries, poll gameplay byte 5BC1==0xFE), N=21 runs across 2026-12-27/28 plus a 2-boot reproduction with the committed script"
    date: "2026-12-29"
    hardware: "Intel i3-N305, LXC guest, 6 vCPU / 8 GB"
  - metric: attract_restart_to_gameplay
    value: "~10 s, deterministic and NOT a re-roll (byte-identical state across consecutive restarts)"
    method: "Enter/1/0 chain from the all-zero attract state; full memory-dump comparison of consecutive restarts (byte-identical twice)"
    date: "2026-12-27"
    hardware: "Intel i3-N305, LXC guest, 6 vCPU / 8 GB"
  - metric: restart_reroll_unit
    value: "one FULL cold boot (~265 s); restarts and day-poke game-overs never re-roll the start state"
    method: "restart chains with register-dump comparison (init key + start-room display); a day-poke game-over carried the burned day into the next restart (pollutes lineage)"
    date: "2026-12-28"
    hardware: "Intel i3-N305, LXC guest, 6 vCPU / 8 GB"
  - metric: first_step_fire
    value: "the first cell tick from a fresh spawn fires DEC(init key) in ANY walk direction (4/4 directions reproduced the same fire)"
    method: "1-tap bursts in all 4 directions from the same spawn, register-diff per burst"
    date: "2026-12-28"
    hardware: "Intel i3-N305, LXC guest, 6 vCPU / 8 GB"
  - metric: spawn_door_capture_cost
    value: "~15 s per door-table capture from a spawn (every spawn neighbor is a door cell)"
    method: "o-burst captures from fresh boots, runs 20-21"
    date: "2026-12-28"
    hardware: "Intel i3-N305, LXC guest, 6 vCPU / 8 GB"
  - metric: burst_speed_survival
    value: "continuous 14-tap bursts at ~70 ms/tap survive interior guardians; spaced taps die at ~7-12 s without firing"
    method: "comparison across run logs (death timestamps by tap spacing), runs 20-21"
    date: "2026-12-28"
    hardware: "Intel i3-N305, LXC guest, 6 vCPU / 8 GB"
prerequisites:
  - "ZEsarUX installed (headless build is fine) with the remote protocol enabled"
  - "A .tzx/.tap of the target game and its bench helper scripts (boot_game.py, zrclib)"
steps:
  - "Boot headless, DETACHED: a ~265 s cold boot exceeds most tool-call windows, so nohup the boot script and poll a state file"
  - "After every boot read the init key + start-room display BEFORE planning anything; roll -> read -> decide -> use or discard"
  - "Capture with the fire laws: first capture from a spawn is one 1-tap burst in any direction (~15 s); on a fire settle ~8 s, full dump, snapshot"
  - "Log every row append-only (before/after registers) so fires and self-loops stay distinguishable; discarded rolls get logged too"
gotchas:
  - "Restart is NOT a re-roll: the ~10 s attract restart returns a byte-identical start state; only a full ~265 s cold boot re-rolls"
  - "Day-poke game-overs pollute the NEXT restart (day carries): a contaminated lineage stays contaminated until a full boot"
  - "Never poke the engine-maintained position byte: it rewrites to 00 within a second and the poke wedges the walker"
  - "Fires = room/key register CHANGES between dumps; self-loops = live-position reset with NO register change; never trust the death flag alone"
  - "The in-game day counter burns at a VARIABLE rate in abnormal states (00->28 BCD in ~6 min observed): read it before and after every phase"
  - "Placement is achieved by walking, never by poking: position pokes stick in memory but do not move the player, warps wedge the walker"
  - "Backgrounded subprocess pipes can hang the parent: prefer nohup + poll, and keep the walk phase in its own process"
verification:
  - date: "TODO_DATE"
    by: "TODO_VERIFIER — the person or CI run that re-executes this recipe"
    status: pending
sources:
  - "https://github.com/chernandezba/zesarux"
contribution: null
---

# Scripted-emulator boot-lottery bench: measuring randomized start states

## Summary

> **Status: agent-contributed (21 autonomous runs 2026-12-27/28), human-review
> pending** (verification log at page bottom).

This recipe measures the **boot lottery**: some old games randomize their
start state (start room, spawn cell, initial key) on every cold boot. When
your analysis needs a *specific* start state, you must roll the emulator
repeatedly, detect what you got, and either use it or throw it away. This
page is the measured methodology: exact commands, timings, detection laws,
and the traps that cost us days.

Everything below was measured on the reference environment against a
Knight-Lore-architecture game (1984-style isometric engine). The *laws*
(state-detection patterns, restart semantics, timing structure) generalize
to any ROM with randomized start state; the *addresses* are game-specific.

## Execution risk

**Low.** All commands are read-only emulation against a disposable
emulator instance. The expensive resource is wall-clock: a cold boot is
~265 s; a bad plan can burn hours. The laws below exist to keep the burn
rate down.

## Environment

- Hardware: i3-N305 LXC (6 vCPU / 8 GB RAM).
- OS: Debian 12.
- Emulator: ZEsarUX 12.0 (headless, ZRCP remote-command protocol on TCP).
- Driver: ~200-line Python module (`zrclib`) wrapping ZRCP: connect,
  smartload, poke, read memory, dump, screenshot, tap keys.
- Target: ZX Spectrum 48K ROM + .tzx tape load.

## Facts

| Metric | Value | Method | Date |
|---|---|---|---|
| cold_boot_to_gameplay | ~265 s best case; 392-479 s with retry rounds (21 runs + 2-boot reproduction) | wall-clock around `boot_game.py` incl. menu-retry rounds | 2026-12-29 |
| attract_restart_to_gameplay | ~10 s (deterministic, NOT a re-roll) | Enter/1/0 from all-zero attract state, byte-compare consecutive restarts | 2026-12-27 |
| restart_reroll_unit | ONE full boot only | restarts within a title lineage are byte-identical; day-poke game-overs do not re-roll either | 2026-12-28 |
| first_step_fire | the first cell tick from a fresh spawn fires DEC(init key) in ANY direction | 4/4 walk directions reproduced the same fire from the 2F spawn | 2026-12-28 |
| spawn_fire_rate | ~15 s per door-table capture from a spawn (every spawn neighbor is a door cell) | o-burst captures, runs 20-21 | 2026-12-28 |
| burst_speed_survival | continuous 14-tap bursts at ~70 ms beat the interior guardians; spaced taps die at ~7-12 s | comparison across v9/v10 runs | 2026-12-28 |
| zrcp_round_trip | tens of ms per command on LAN | zrclib command timing | 2026-12-28 |

## The laws (what we measured)

### 1. The boot lottery is real and cheap to sample — but expensive to re-roll

Cold boots roll the start state (start room + spawn cell + init key).
Across our runs we observed 3 distinct start states (46/0x8F, 44/0x44,
44/0x2F in room/key notation). The rules that matter:

- **Restart ≠ re-roll.** Restarting from the attract state re-enters
  gameplay in ~10 s but returns the **byte-identical** start state. Only a
  full ~265 s cold boot re-rolls the dice. Plan your roll budget around
  265 s per sample, not 10 s.
- **A contaminated lineage stays contaminated.** A game-over caused by
  pokes pollutes the next *restart* (day carries over). Only a full boot
  cleans the slate.

### 2. Read the roll before you plan anything

After every boot, read the init key + start room display **before**
planning walks. In our game the pair lives at fixed addresses (5C10 =
init key, 5BAD = start room display); a boot is only useful if it matches
a state you can act on. Roll → read → decide → use or discard.

### 3. First-step fires are the cheapest captures on the board

The law that unlocked everything: **from a fresh spawn, the first cell
tick fires DEC(init key) in any direction.** Consequences:

- Every spawn neighbor is a door cell → a door-table capture costs ~15 s
  (one burst + one poll), from any boot, no walking plan needed.
- Direction does not matter for the *first* fire. Do not burn time on
  approach planning for a first capture.
- If the init key's decrement is itself a door key, a fresh spawn is a
  capture factory.

### 4. Detection: what counts as an event

Two dump-series rules that prevent false readings:

- **Fires** = the room/key registers *changed* between dumps.
- **Self-loops** = the live position pair *reset* with no register change
  (the player stepped onto a door whose label is the room they were
  already in: invisible to the fire detector, revealed only by the
  position reset).
- **Never trust the death flag alone**: it also sets on death-reloads with
  no room change.

### 5. State hygiene

- Dump + snapshot FIRST in any unknown room, then move. A guardian can
  kill in ~1-2 s, and a restore resets the guardian camp, making the same
  kill repeat deterministically (14/14 in one session).
- The in-game day counter burns at a *variable* rate when the game is in
  an abnormal state (observed 00→28 BCD in ~6 min). Read it before and
  after every phase; never assume a rate.
- The engine maintains its own position outputs: pokes to position
  registers stick in memory but do not move the player, and warp attempts
  wedge the walker. Placement is achieved by walking, never by poking.

## Steps

### 1. Boot headless, detached

A cold boot (~265 s) exceeds most tool-call windows: launch it detached
and poll.

```bash
nohup python3 boot_game.py > boot_roll.log 2>&1 &
```

Poll the state file (the bench writes the init key + start room + day
after the title screen) until gameplay is detected.

### 2. Read the roll

```python
from zrclib import ZRC
z = ZRC()
state = z.dump("/tmp/poll.bin", 0x5B00, 352)
init_key = state[0x110]      # 5C10
start_room = state[0xAD]     # 5BAD
day = state[0x119]           # 5BB9
```

Decide: act on this state (walk plan) or discard (another detached boot).

### 3. Capture with the fire laws

First capture from a spawn: 1-tap burst in any direction, poll the
room/key registers, diff against the pre-burst dump. On a fire: settle
~8 s, full dump (walls fingerprint), snapshot. Log every row with a
before/after register set, or you will not be able to distinguish a fire
from a self-loop later.

### 4. Discard rolls honestly

A run log with no discarded rolls is suspicious. Randomized boot states
mean most boots are unusable for a specific plan; our real logs discard
~half of all boots. Log the roll, the reason for discard, and keep the
jsonl append-only.

## Gotchas

- **Restart is not a re-roll.** The ~10 s restart returns a byte-identical
  state. Any "cheap re-roll" plan based on restarts is dead on arrival.
- **Do not poke 5C08 (byte0)**: the engine rewrites it to 00 within a
  second, and the poke wedges the walker.
- **Emulator command latency is fine; boot time is the budget.** ZRCP
  round-trips are tens of ms; never optimize those, optimize the *number
  of boots*.
- **Backgrounded subprocess pipes hang the parent**: prefer nohup +
  poll, and keep the walk phase in its own process.

## Verification

Status: agent-contributed (2026-12-28/29), human-review pending. The
facts above were measured across 21 autonomous runs logged in append-only
jsonl; scripts and raw outputs are committed in the repo's
`measurements/` directory.

| Date | By | Status |
|---|---|---|
| 2026-12-27/28 | author runs (21 runs, raw logs in /measurements/) | pass (measured) |
| 2026-12-29 | reproduction run with the committed script (N=2 boots) | pass — boots rolled two DIFFERENT start states (44/0x2F, 46/0xB3), confirming the lottery; per-boot wall-clock 392 s / 479 s incl. retry rounds (raw output committed) |
| TODO_DATE | TODO_VERIFIER — independent reproduction | pending |

Raw evidence: `measurements/measure-zx-boot-lottery.sh` plus captured
outputs `zx-boot-lottery-2026-12-28.txt` in the repo's `measurements/`
directory. Re-run the script against your own emulator + game and compare
method-for-method.

## See also

- [Knight's Curse remake](https://github.com/dopitrik) (the target game)
- Planned companion: ROM disassembly methodology with z80dasm
