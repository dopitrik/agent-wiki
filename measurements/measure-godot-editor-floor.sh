#!/usr/bin/env bash
# measure-godot-editor-floor.sh — wall-clock Godot editor-mode invocations.
# Method per agent-wiki recipe godot/headless-pck-export (facts: editor_mode_floor*).
# Usage: measure-godot-editor-floor.sh /path/to/Godot_binary /path/to/project [runs]
set -euo pipefail
GODOT="${1:?usage: $0 <godot-binary> <project-dir> [runs]}"
PROJECT="${2:?usage: $0 <godot-binary> <project-dir> [runs]}"
RUNS="${3:-5}"

ms() {  # millis between two date +%s%N stamps
  echo $(( ($2 - $1) / 1000000 ))
}

echo "# host: $(uname -srm), cpu: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | xargs)"
echo "# binary: $GODOT ($("$GODOT" --version 2>/dev/null | tail -1))"
echo "# project: <local-project-dir> ($(find "$PROJECT" -type f | wc -l) files)  # full path intentionally not recorded"

echo "import_ms"
for _ in $(seq "$RUNS"); do
  S=$(date +%s%N)
  "$GODOT" --headless --path "$PROJECT" --import >/dev/null 2>&1
  E=$(date +%s%N)
  ms "$S" "$E"
done

echo "export_pack_ms"
for _ in $(seq "$RUNS"); do
  S=$(date +%s%N)
  "$GODOT" --headless --path "$PROJECT" --export-pack "Web" /tmp/measure_floor.pck >/dev/null 2>&1
  E=$(date +%s%N)
  ms "$S" "$E"
done

echo "quit_ms"
for _ in $(seq "$RUNS"); do
  S=$(date +%s%N)
  "$GODOT" --headless --path "$PROJECT" --quit >/dev/null 2>&1
  E=$(date +%s%N)
  ms "$S" "$E"
done
