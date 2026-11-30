"""Decode saved MP2650 observations offline; never access or program a device.

Bit meanings: MPS MP2650 Rev 1.0, REG08/09/0A/13 tables. ACOK=1 means
input power good; the old OEM header's inverse labels are not used.
The OEM dump order is checked against the pinned Oplus dump_registers()
implementation. ADC conversions and charging acceptance are intentionally
not inferred from a register snapshot.
"""
import argparse
import json
from pathlib import Path
import re


def decode(regs):
    if any(n not in regs or not 0 <= regs[n] <= 255 for n in (8, 9, 10, 19)):
        raise ValueError('Missing or invalid MP2650 configuration/status bytes')
    control, timers, ntc, status = (regs[n] for n in (8, 9, 10, 19))
    return dict(raw={f'{k:02x}': f'{v:02x}' for k, v in sorted(regs.items())},
        charge_enable_bit=bool(control & 0x10), otg_enable_bit=bool(control & 0x20),
        bfet_enable_bit=bool(control & 0x02),
        watchdog_seconds=(0, 40, 80, 160)[(timers >> 4) & 3],
        safety_timer_enabled=bool(timers & 8), termination_enabled=bool(timers & 0x40),
        ntc_mode=('JEITA', 'standard', 'standard', 'disabled')[(ntc >> 4) & 3],
        input_power_good=bool(status & 2),
        charge_phase=('not-charging', 'pre-charge', 'fast-charge', 'termination')[(status >> 2) & 3],
        adc_interpretation='NOT QUALIFIED', charging_acceptance=False)


def parse(text):
    result = []
    for line in text.splitlines():
        if 'mp2650_dump_reg:' in line:
            payload = line.split('mp2650_dump_reg:', 1)[1].split('[reg48=', 1)[0]
            words = [int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]+)', payload)]
            if len(words) != 35 or any(v > (65535 if i == 0x1c else 255) for i, v in enumerate(words)):
                raise ValueError('Unexpected OEM dump layout; do not guess register offsets')
            item = decode(dict(enumerate(words)))
            item['source'] = 'saved-oem-dump'
            result.append(item)
        elif 'read_only=1 adc_freshness=unqualified' in line and 'reg00=' in line:
            pairs = re.findall(r'\breg([0-9a-f]{2})=([0-9a-f]{2})\b', line)
            regs = {int(k, 16): int(v, 16) for k, v in pairs}
            if len(regs) != len(pairs):
                raise ValueError('Duplicate observer register')
            item = decode(regs)
            item['source'] = 'saved-project-observer'
            result.append(item)
    if not result:
        raise ValueError('No complete MP2650 snapshot found')
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input', type=Path)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    result = parse(args.input.read_text(encoding='utf-8', errors='replace'))
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(f'Decoded {len(result)} saved snapshots; charging remains unqualified')


if __name__ == '__main__':
    main()
