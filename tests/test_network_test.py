"""Synthetic fixtures only. No private console files or executables required."""
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import network_test as nt


def make_sfo():
    fields = {'TITLE_ID': 'TEST00001', 'APP_VER': '01.09', 'VERSION': '01.02',
              'PS3_SYSTEM_VER': '02.0000', 'LICENSE': 'private'}
    keys, values, directory = bytearray(), bytearray(), bytearray()
    for name, value in fields.items():
        size = len(value) + 1
        directory.extend(struct.pack('<HHIII', len(keys), 0x204, size, size, len(values)))
        keys.extend(name.encode() + b'\0')
        values.extend(value.encode() + b'\0')
    offset = 20 + len(directory)
    return struct.pack('<4sIIII', b'\0PSF', 257, offset, offset + len(keys), len(fields)) + (
        directory + keys + values)


class TestNetworkTest(unittest.TestCase):
    def test_record_is_independent(self):
        record = json.loads(nt.RECORD.read_bytes())
        self.assertEqual(set(record['files']), set(nt.INPUTS))
        self.assertEqual(record['target'], 'network-test-ps3')
        self.assertEqual(record['title_id'], 'NPJB90625')
        for entry in record['files'].values():
            self.assertGreater(entry['bytes'], 0)
            self.assertRegex(entry['sha256'], r'^[0-9a-f]{64}$')
        self.assertFalse({'candidate_bytes', 'matched_bytes', 'percent'} & record.keys())
        inventory = record['inventory']
        self.assertLessEqual(inventory['repeated_paths'],
                             inventory['archive_entries'] - inventory['unique_paths'])
        self.assertEqual(record['bonfire']['layout_pairs'][1], [3010005, 3010019])
        group = record['smithbox']
        self.assertEqual(group['acquisition_hits_within_group'], [group['control_id']])
        self.assertEqual(group['english_names_within_group'], [group['control_id']])
        self.assertNotIn(group['control_id'], group['item_ids'])

    def test_reject_unknown_copy_before_parsing(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / 'PARAM.SFO').write_bytes(b'unknown')
            with self.assertRaisesRegex(ValueError, 'unsupported fingerprint'):
                nt.measure(path, {})

    def test_public_fields_and_architecture(self):
        header = bytearray(256)
        struct.pack_into('>4s44xQ', header, 0, b'SCE\0', 144)
        struct.pack_into('>4sBB12xH', header, 144, b'\x7fELF', 2, 2, 21)
        info = nt.identity(make_sfo(), header)
        self.assertEqual(info['title_id'], 'TEST00001')
        self.assertEqual(info['architecture'], 'PowerPC64')
        self.assertNotIn('private', json.dumps(info))
        header[149] = 1
        with self.assertRaisesRegex(ValueError, 'ELF'):
            nt.identity(make_sfo(), header)

    def test_repeated_paths_must_agree(self):
        data = bytearray(112) + b'menu/example.esd\0'
        struct.pack_into('>4s5xB2xIQ8xQ', data, 0, b'BHF4', 1, 2, 64, 24)
        for i in range(2):
            struct.pack_into('>QII', data, 72 + 24 * i, 3, i * 3, 112)
        _, stats = nt.archive(data, io.BytesIO(b'abcabc'))
        self.assertEqual((stats['archive_entries'], stats['unique_paths']), (2, 1))
        self.assertEqual((stats['esd_entries'], stats['esd_paths']), (2, 1))
        with self.assertRaisesRegex(ValueError, 'conflicting'):
            nt.archive(data, io.BytesIO(b'abcxyz'))
        with self.assertRaisesRegex(ValueError, 'short'):
            nt.archive(data, io.BytesIO(b'abc'))

    def test_param_id_is_the_directory_key(self):
        data = bytearray(96)
        struct.pack_into('>I6xH', data, 0, 96, 2)
        struct.pack_into('>II4xII', data, 64, 123, 88, 456, 92)
        self.assertEqual(nt.item_rows(data), {123: bytes(4), 456: bytes(4)})
        struct.pack_into('>I', data, 76, 123)
        with self.assertRaisesRegex(ValueError, 'PARAM'):
            nt.item_rows(data)

    def test_empty_and_absent_text(self):
        data = bytearray(56)
        struct.pack_into('>III', data, 12, 1, 3, 40)
        struct.pack_into('>IIIIII', data, 28, 0, 20, 22, 0, 52, 54)
        data[55] = 65
        self.assertEqual(nt.text_ids(data), {22})
        data[54:] = '\u3000\0'.encode('utf-16-be')
        self.assertEqual(nt.text_ids(data), {22})
        self.assertEqual(nt.text_ids(data, visible=True), set())

    def test_pair_rank_and_whole_file_control(self):
        data = bytearray(512)
        struct.pack_into('>II', data, 16, 64, 512)
        struct.pack_into('>H', data, 42, 10)
        for j in range(10):
            offset = 384 + 4 * j
            key = (3010002 if j < 5 else 3010016) + j % 5
            struct.pack_into('>I12xI', data, 68 + 32 * j, offset, key)
            struct.pack_into('>f', data, offset, 90 - 10 * (j % 5) + j // 5)
        pairs = nt.bonfire(data)['layout_pairs']
        self.assertEqual(pairs[1], [3010005, 3010019])
        ids = [k for i, pair in enumerate(pairs) if i != 1 for k in pair]
        labels = [10100, 10102, 10103, 10104, 19004, 19000, 19002, 19003]
        blob = b''.join(struct.pack('<I', k) for k in ids + labels)
        image = Mock(b=blob)
        image.at.return_value = blob
        nt.check_pc(image, 20, 40, len(blob), pairs)
        image.at.return_value = blob + struct.pack('<I', 19001)
        with self.assertRaisesRegex(ValueError, 'text ID'):
            nt.check_pc(image, 20, 40, len(blob), pairs)
        image.at.return_value = blob
        image.b += struct.pack('<I', 3010005)
        with self.assertRaisesRegex(ValueError, 'layout ID'):
            nt.check_pc(image, 20, 40, len(blob), pairs)


if __name__ == '__main__':
    unittest.main()
