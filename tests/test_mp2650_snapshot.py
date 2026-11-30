import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts/device_audit'))
from decode_mp2650_snapshot import decode, parse


class Mp2650SnapshotTests(unittest.TestCase):
    def test_datasheet_acok_polarity_and_observed_configuration(self):
        actual = decode({8: 0x16, 9: 0x16, 10: 0x36, 19: 0x3b})
        self.assertTrue(actual['input_power_good'])
        self.assertEqual(actual['charge_phase'], 'fast-charge')
        self.assertEqual(actual['watchdog_seconds'], 40)
        self.assertEqual(actual['ntc_mode'], 'disabled')
        self.assertFalse(actual['safety_timer_enabled'])
        self.assertFalse(actual['termination_enabled'])
        self.assertFalse(actual['charging_acceptance'])
        self.assertFalse(decode({8: 0, 9: 0, 10: 0, 19: 0})['input_power_good'])

    def test_incomplete_and_duplicate_observations_fail(self):
        with self.assertRaises(ValueError):
            parse('read_only=1 adc_freshness=unqualified reg00=00 reg08=16')
        with self.assertRaises(ValueError):
            parse('read_only=1 adc_freshness=unqualified reg00=00 reg08=16 reg09=16 reg0a=36 reg13=3b reg13=00')
        with self.assertRaises(ValueError):
            parse('mp2650_dump_reg: [0x00, 0x01]')

    def test_oem_word_read_does_not_shift_following_registers(self):
        words = [0] * 35
        words[8], words[9], words[10], words[19], words[28] = 0x16, 0x16, 0x36, 0x3b, 0x3040
        text = 'mp2650_dump_reg: [' + ','.join(hex(v) for v in words) + '], [reg48=0xea]'
        actual = parse(text)[0]
        self.assertEqual(actual['raw']['1c'], '3040')
        self.assertEqual(actual['raw']['1d'], '00')
        self.assertEqual(actual['charge_phase'], 'fast-charge')


if __name__ == '__main__':
    unittest.main()
