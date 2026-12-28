# Evidence directory

Raw measurement scripts and captured outputs backing the facts in the
recipes. Chain of trust: **claim → method (in recipe front matter) →
script here → raw output here → reproduction by you.**

Every file here is sanitized: no LAN IPs, no hostnames beyond engine/tool
versions, no secrets (sanitize.py also scans this directory).

## Files

| File | Backs | Recipe fact |
|---|---|---|
| `measure-godot-editor-floor.sh` | the measurement method | godot: editor_mode_floor*, run_mode_quit_time* |
| `godot-4.4.1-floor-2026-12-28.txt` | raw output | godot: 4.4.1 baseline (floor ~5.2 s, quit 1.18 s) |
| `godot-4.8-floor-2026-12-28.txt` | raw output | godot: 4.8 benchmark (floor ~3.1 s, quit ~0.36 s) |
| `measure-lxc-lifecycle.sh` | the measurement method | hermes: pct_create/start/first_exec/exec-overhead |
| `lxc-lifecycle-2026-12-28.txt` | raw output | hermes: pct exec ~680 ms vs lxc-attach ~6 ms; create ~3.7-4.1 s, start ~1.7 s |

## Reproduce

```bash
# godot (any version, any project):
./measure-godot-editor-floor.sh /path/to/Godot_binary /path/to/project 5

# lxc (run ON the Proxmox node; adjust TPL/STORAGE at the top of the script):
./measure-lxc-lifecycle.sh 998 3
```

Numbers from different hardware will differ; the method is what must match.
Append your raw output to a PR and the comparison is mechanical.
