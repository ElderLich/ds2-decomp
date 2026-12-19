"""The public register must preserve prior matches and distinguish inventory from research."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import history
from match import manifest, manual_rvas
from progress import RECORD, generate, classify, console_study
import network_test


class ProgressTests(unittest.TestCase):
    def test_compiler_identity_is_bound_to_each_edition(self):
        for key in history.EDITIONS:
            record = json.loads(RECORD.read_bytes())
            report = record['reports'][key]
            report['backend_sha256'] = '0' * 64
            with self.assertRaisesRegex(ValueError, 'unreviewed compiler for ' + key):
                generate(record)

    def test_inventory_and_coverage(self):
        record = json.loads(RECORD.read_bytes())
        payload = json.loads(generate(record).removeprefix('window.LEDGER=').removesuffix(';\n'))
        self.assertEqual(set(payload['targets']), {'original', 'scholar'})
        self.assertEqual(payload['networkTest'], json.loads(network_test.RECORD.read_bytes()))
        for key, dataset in payload['targets'].items():
            _, index = manifest(key)
            self.assertEqual(dataset['ida'], len(index) - len(manual_rvas(key)))
            self.assertEqual(dataset['count'], dataset['classes']['candidate'])
            self.assertEqual(dataset['count'] + len(dataset['excluded']), len(index))
            self.assertEqual(dataset['size'], sum(n for n, flag in index.values() if flag == 'candidate'))
            self.assertEqual(dataset['size'], sum(dataset['bins']))
            self.assertEqual(len(dataset['tracked']), len(record['reports'][key]['rows']))
            for t in dataset['tracked']:
                if t['result'] == 'exact':
                    self.assertEqual(index[int(t['rva'], 16)], (t['compiled'], 'candidate'))

    def test_console_resources_cannot_award_matches(self):
        record = json.loads(network_test.RECORD.read_bytes())
        with self.assertRaisesRegex(ValueError, 'unexpected console fields'):
            console_study(dict(record, matched_bytes=10))
        with self.assertRaisesRegex(ValueError, 'wrong Network Test build'):
            console_study(dict(record, title_id='OTHER'))
        record['inventory']['unique_paths'] = record['inventory']['archive_entries'] + 1
        with self.assertRaisesRegex(ValueError, 'archive counts'):
            console_study(record)

    def test_associations_cannot_award_credit(self):
        row = dict(rva='0x20', confidence='high', owner='Menu', evidence='Call site', status='exact')
        groups = [dict(id='menus', label='Menus', original=[row])]
        index = {32: (5, 'candidate')}
        self.assertNotIn('status', classify(groups, 'original', index)[0])
        with self.assertRaisesRegex(ValueError, 'unknown or duplicate'):
            classify(groups, 'original', {})
        groups[0]['original'].append(row)
        with self.assertRaisesRegex(ValueError, 'unknown or duplicate'):
            classify(groups, 'original', index)

    def test_checkpoint_retention(self):
        first = history.load()[0]
        self.assertEqual(first['commit'], history.INITIAL)
        for key in history.EDITIONS:
            point = first[key]
            changed = deepcopy(point['exact'])
            rva = next(iter(changed))
            changed[rva] += 1
            with self.assertRaisesRegex(ValueError, 'regressed'):
                history.check_retained(point, point['sha256'], changed)
            del changed[rva]
            with self.assertRaisesRegex(ValueError, 'regressed'):
                history.check_retained(point, point['sha256'], changed)
            with self.assertRaisesRegex(ValueError, 'image has changed'):
                history.check_retained(point, 'other', point['exact'])

    def test_duplicate_checkpoint(self):
        first = history.load()[0]
        with self.assertRaisesRegex(ValueError, 'invalid checkpoint'):
            history.check_entries([first, first])


if __name__ == '__main__':
    unittest.main()
