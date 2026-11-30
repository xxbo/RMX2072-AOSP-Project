"""Passively record recovery COM/ADB transitions; never open or reset a handset."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time

from serial.tools.list_ports import comports


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--adb', required=True)
    p.add_argument('--seconds', type=int, default=900)
    a = p.parse_args()
    if not 1 <= a.seconds <= 3600:
        p.error('Use a bounded 1..3600 second capture')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    previous = None
    adb_at = start
    heartbeat = start
    adb = []
    with a.output.open('x', encoding='utf-8') as log:
        while time.monotonic() - start < a.seconds:
            ports = sorted((dict(port=x.device, vid=x.vid, pid=x.pid,
                                 description=x.description)
                            for x in comports()), key=lambda x: x['port'])
            now = time.monotonic()
            if now >= adb_at:
                try:
                    r = subprocess.run([a.adb, 'devices', '-l'],
                                       capture_output=True, timeout=2)
                    adb = [line for line in r.stdout.decode('utf-8', 'replace').splitlines()
                           if line.strip() and not line.startswith('List of devices')]
                    if r.returncode:
                        adb = ['query_failed:' + str(r.returncode)]
                except subprocess.TimeoutExpired:
                    adb = ['query_timeout']
                adb_at = time.monotonic() + 3
            state = dict(ports=ports, adb=adb,
                         edl=[x['port'] for x in ports
                              if (x['vid'], x['pid']) == (0x05c6, 0x9008)])
            if state != previous or now >= heartbeat:
                row = dict(utc=datetime.now(timezone.utc).isoformat(),
                           elapsed_seconds=round(now - start, 3),
                           kind='transition' if state != previous else 'heartbeat',
                           **state)
                text = json.dumps(row)
                log.write(text + '\n')
                log.flush()
                print(text, flush=True)
                previous = state
                heartbeat = now + 30
            time.sleep(.25)
        row = dict(utc=datetime.now(timezone.utc).isoformat(), kind='capture_complete',
                   elapsed_seconds=round(time.monotonic() - start, 3))
        log.write(json.dumps(row) + '\n')
        print(json.dumps(row), flush=True)


if __name__ == '__main__':
    main()
