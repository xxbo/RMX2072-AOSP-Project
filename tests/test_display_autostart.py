"""Exercise the actual boot decision without a host and preserve failed-boot recovery."""
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BASH = os.environ.get('RMX_TEST_BASH') or (shutil.which('bash') if os.name != 'nt' else None)
sys.path.insert(0, str(ROOT/'scripts/device_audit'))
from run_ufs_trial import host_display_gate


@unittest.skipUnless(BASH, 'Set RMX_TEST_BASH to a POSIX bash executable')
class AutostartBootTests(unittest.TestCase):
    def run_boot(self, previous='none', autostart=True, token=None):
        source = (ROOT/'device/realme/bladerunner_48m/bootstrap/m1-autoboot.sh').read_text()
        block = source.split('# A staged display experiment', 1)[1].split('# A real RTC', 1)[0]
        block = '# A staged display experiment'+block
        with tempfile.TemporaryDirectory(prefix='rmx-autostart-') as tmp:
            d = Path(tmp)
            (d/'run').mkdir()
            (d/'m3-display-staged').touch()
            if autostart:
                (d/'m3-display-autostart').touch()
            if token is not None:
                (d/'run/m3-display-start').write_text(token+'\n')
            # Substitute only device paths/commands; run the real decision block.
            for path in ('/run', '/m3-display-autostart', '/m3-display-staged', '/dev/kmsg'):
                block = block.replace(path, d.as_posix()+path)
            (d/'dev').mkdir()
            block = block.replace('/bin/busybox sh /diag-init.sh', 'diag')
            block = block.replace('/bin/first-stage-witness recovery-stop-watchdog', 'stop_watchdog')
            block = block.replace('/bin/reboot-edl edl', 'bash -c "exit 47"')
            block = block.replace('$(cat /proc/uptime)', '1.00 1.00')
            script = d/'boot.sh'
            script.write_text('set -eu\nboot=test-boot\nprevious='+shlex.quote(previous)+'''
mark() { echo MARK=$1; }
diag() { echo DIAG; }
stop_watchdog() { echo STOP_WATCHDOG; }
sleep() { [ "$1" != 1 ] || exit 48; }
'''+block)
            r = subprocess.run([BASH, script.as_posix()], capture_output=True, text=True, timeout=5)
            events = d/'run/m1-autoboot.events'
            return r.returncode, r.stdout, events.read_text() if events.exists() else '', (d/'run/m3-display-gate-ready').exists()

    def test_no_previous_boot_starts_locally_without_console_or_host(self):
        rc, out, events, gate = self.run_boot()
        self.assertEqual(rc, 0)
        self.assertEqual(out, 'MARK=attempt\n')
        self.assertIn('M1EVENT autonomous=1\n', events)
        self.assertIn('M1EVENT display_autostart=1\n', events)
        self.assertFalse(gate)

    def test_retained_previous_boot_starts_locally(self):
        self.assertEqual(self.run_boot('boot=old state=retained')[0], 0)

    def test_failed_or_damaged_journal_still_enters_recovery(self):
        for previous in ('boot=old state=attempt', 'unreadable', 'boot=old state=expired'):
            with self.subTest(previous=previous):
                rc, out, events, gate = self.run_boot(previous)
                self.assertEqual(rc, 47)
                self.assertIn('MARK=recovery', out)
                self.assertNotIn('MARK=attempt', out)
                self.assertEqual(events, '')

    def test_diagnostic_variant_still_waits_for_host(self):
        rc, _, events, gate = self.run_boot(autostart=False)
        self.assertEqual(rc, 48)
        self.assertEqual(events, '')
        self.assertTrue(gate)

    def test_diagnostic_variant_requires_matching_boot_token(self):
        self.assertNotEqual(self.run_boot(autostart=False, token='old-boot')[0], 0)
        rc, _, events, _ = self.run_boot(autostart=False, token='test-boot')
        self.assertEqual(rc, 0)
        self.assertIn('M1EVENT autonomous=0\n', events)


class ObserverSelectionTests(unittest.TestCase):
    def test_legacy_staged_image_still_uses_host_observer(self):
        self.assertTrue(host_display_gate({'display_staged': True}))

    def test_autostart_never_launches_gate_writer(self):
        self.assertFalse(host_display_gate(dict(display_staged=True, display_autostart=True, autonomous_ufs=True)))
        self.assertFalse(host_display_gate({}))

    def test_invalid_policy_rejected(self):
        for value in ({'display_autostart': True}, {'display_autostart': 'false'},
                      {'display_autostart': True, 'display_staged': True}):
            with self.assertRaises(ValueError):
                host_display_gate(value)


if __name__ == '__main__':
    unittest.main()
