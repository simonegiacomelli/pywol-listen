# pywol-listen

Turn Wake-on-LAN magic packets into local actions. 📡

Home Assistant (or anything that sends WoL) fires a broadcast magic packet at a
**fake MAC** that no real NIC owns. `pywol-listen` catches it on `udp/9` and runs
the matching action — so a "wake" button becomes a *suspend* or *beep* button.

- 🎯 **IP-independent** — matches on the fake MAC, not the source address.
- 🔌 **Bare-metal aware** — `suspend` only fires on real hardware (VMs/containers skipped via `systemd-detect-virt`).
- 🔊 **Audible feedback** — distinct beeps confirm which packet arrived.
- ♻️ **Dedup** — ignores duplicate packets from dual-homed NICs.

## Actions

| Fake MAC             | Action    |
| -------------------- | --------- |
| `de:ad:be:ef:00:02`  | `suspend` |
| `de:ad:be:ef:00:03`  | `beep`    |

## Run

```bash
./run.sh            # supervised loop, logs to syslog
python3 main.py     # one-shot
python3 main.py --dry   # never actually suspends (beep still fires)
```

No auth — intended for a trusted LAN only.

Sibling project: `pywol-host`, which does the same thing over HTTP.
