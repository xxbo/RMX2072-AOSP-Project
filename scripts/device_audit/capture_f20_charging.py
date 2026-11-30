"""Read the matched F.20 charger topology without changing charging or probing I2C.

Raw evidence stays outside the repository. No partition reads, register writes,
battery overrides, charger resets, GPIO requests or bus scans are performed.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shlex
import subprocess


TOPOLOGY = r'''
for p in /sys/bus/i2c/devices/*; do
    [ -r "$p/name" ] || continue
    echo NODE=$p
    cat "$p/name"
    if [ -L "$p/driver" ]; then readlink -f "$p/driver"; else echo UNBOUND; fi
    if [ -L "$p/of_node" ]; then readlink -f "$p/of_node"; fi
done
for p in /sys/class/power_supply/*; do
    echo SUPPLY=$p
    readlink -f "$p/device"
    readlink -f "$p/device/driver"
    cat "$p/uevent"
done
'''
BOARD = r'''
for link in /sys/bus/i2c/devices/6-005c/of_node /sys/bus/i2c/devices/9-0055/of_node /sys/bus/i2c/devices/9-0068/of_node /sys/bus/i2c/devices/9-0026/of_node /sys/class/power_supply/usb/device/of_node; do
    [ -d "$link" ] || exit 1
    echo NODE=$(readlink -f "$link")
    for f in "$link"/*; do
        [ -f "$f" ] || continue
        echo PROPERTY=${f##*/}
        od -An -tx1 -v "$f"
    done
done
'''


def capture(adb, serial, output):
    output.mkdir(parents=True, exist_ok=False)
    def shell(command):
        return subprocess.check_output([str(adb), '-s', serial, 'exec-out',
            'su -c ' + shlex.quote(command)], timeout=30)
    identity_command = ('getprop ro.build.version.ota; uname -r; '
                        'cat /proc/sys/kernel/random/boot_id; getprop sys.boot_completed')
    before = shell(identity_command)
    lines = before.decode().splitlines()
    if len(lines) != 4 or 'RMX2072_11.F.20' not in lines[0] or not lines[1].startswith('4.19.') or lines[3] != '1':
        raise ValueError('Expected boot-complete RMX2072 F.20 reader')
    records = {'identity-before.txt': before}
    for name, command in [('topology.txt', TOPOLOGY), ('board-properties.txt', BOARD),
        ('battery.txt', 'dumpsys battery'),
        ('charger-log.txt', "dmesg | grep -iE 'mp2650|da9313|smb5|smbchg|vooc|oplus_chg|oppo_chg|bq28|bq27541'"),
        ('power-gpio.txt', 'cat /sys/kernel/debug/gpio')]:
        records[name] = shell(command)
    records['identity-after.txt'] = shell(identity_command)
    for name, data in records.items():
        (output/name).write_bytes(data)
    if before != records['identity-after.txt']:
        raise ValueError('Device identity changed during capture')
    result = dict(utc=datetime.now(timezone.utc).isoformat(), boot_id=lines[2],
        firmware=lines[0], kernel=lines[1], same_boot=True, device_writes=False,
        scope='read-only driver, DT and power_supply evidence; no bus or register probes',
        files={name: hashlib.sha256(data).hexdigest() for name, data in records.items()})
    (output/'result.json').write_text(json.dumps(result, indent=2)+'\n')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--adb', required=True, type=Path)
    p.add_argument('--serial', required=True)
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    if a.output.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        p.error('Keep raw hardware evidence outside the public checkout')
    print(json.dumps(capture(a.adb, a.serial, a.output), indent=2))
