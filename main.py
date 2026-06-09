#!/usr/bin/env python3
"""Trigger local actions from Wake-on-LAN magic packets sent to fake MACs.

Home Assistant sends a broadcast magic packet to a fake MAC (no real NIC owns
it); we catch it on udp/9 and run the matching action. IP-independent, no auth
(trusted network). Sibling of ~/pywol-host, which does the same over HTTP.

Each match is logged to the console; both actions run for real.
"""
import os
import socket
import subprocess
import sys
import time

PORT = 9

# This host can be dual-homed on the LAN, so a single broadcast magic packet is
# delivered once per NIC. Ignore a repeat of the same action within this window.
DEDUP_WINDOW = 1.0  # seconds
_last = {}  # action -> monotonic timestamp of last run

# --dry inhibits the real suspend (handy for testing); beep still fires.
DRY = '--dry' in sys.argv

# fake MAC -> action name
ACTIONS = {
    'de:ad:be:ef:00:02': 'suspend',
    'de:ad:be:ef:00:03': 'beep',
}


def detect_virt():
    """Return (is_bare_metal, label). Suspend is honored only on bare metal
    (systemd-detect-virt reports 'none'); any VM or container is skipped.
    If the detector is missing, default to honoring (treat as bare metal)."""
    try:
        r = subprocess.run(['systemd-detect-virt'], capture_output=True, text=True)
    except OSError:
        return True, 'unknown (detector missing)'
    return r.returncode != 0, (r.stdout.strip() or 'none')


IS_BARE_METAL, VIRT = detect_virt()


def _beep(freq):
    os.system('beep -f %d -l 100' % freq)


def suspend():
    # Immediate audible feedback that the suspend packet arrived. Its own,
    # lower tone (400 Hz) sets it apart from the plain beep action (700 Hz).
    # Fires regardless of --dry / virt, just like the beep action.
    _beep(400)
    if DRY:
        print('ignoring suspend (--dry)', flush=True)
        return
    if not IS_BARE_METAL:
        print('ignoring suspend (not bare metal: %s)' % VIRT, flush=True)
        return
    os.system('systemctl suspend')


def beep():
    _beep(700)


HANDLERS = {'suspend': suspend, 'beep': beep}


def parse_mac(data):
    """Return the target MAC of a magic packet (6x 0xFF + MAC x16), else None."""
    i = data.find(b'\xff' * 6)
    if i < 0:
        return None
    mac = data[i + 6:i + 12]
    if len(mac) != 6 or data[i + 6:i + 102] != mac * 16:
        return None
    return ':'.join('%02x' % b for b in mac)


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('', PORT))
    print('virt=%s -> suspend %s%s' % (
        VIRT, 'enabled' if IS_BARE_METAL else 'disabled',
        ' (--dry: forced off)' if DRY else ''), flush=True)
    print('listening on udp/%d; armed: %s' % (PORT, ACTIONS), flush=True)
    while True:
        data, addr = sock.recvfrom(2048)
        action = ACTIONS.get(parse_mac(data))
        if action:
            now = time.monotonic()
            if now - _last.get(action, float('-inf')) < DEDUP_WINDOW:
                print('from %s -> %s (deduped)' % (addr[0], action), flush=True)
                continue
            _last[action] = now
            print('from %s -> %s' % (addr[0], action), flush=True)
            HANDLERS[action]()


if __name__ == '__main__':
    main()
