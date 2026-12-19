from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from provenance import rich_entries, unwind_ranges


class FakeImage:
    def __init__(self, ranges, flags):
        self.table = b''.join(struct.pack('<III', a, b, 0x200 + 4*i)
                              for i, (a, b) in enumerate(ranges))
        self.flags = flags

    def at(self, address, size):
        if address == 0x100 and size == len(self.table):
            return self.table
        if address >= 0x200 and size == 4:
            return struct.pack('<I', 1 | (self.flags[(address-0x200)//4] << 3))
        raise ValueError('unexpected image access')


class Provenance(unittest.TestCase):
    def rich_fixture(self):
        # Rotation by 32 leaves the first ID intact. The second wraps its high bit.
        mask = 64 + 0x1234abcd + 0x0643bde1
        words = [0x536e6144, 0, 0, 0, 0x1234abcd, 32, 0x8321def0, 1]
        return (bytes(60) + struct.pack('<I', 104) +
                struct.pack('<8I', *(w ^ mask for w in words)) + b'Rich' + struct.pack('<I', mask))

    def test_rich_header(self):
        self.assertEqual(rich_entries(self.rich_fixture()), [
            dict(product='0x1234', build=0xabcd, count=32),
            dict(product='0x8321', build=0xdef0, count=1),
        ])

    def test_rejects_bad_rich_data(self):
        data = self.rich_fixture()
        for bad in (data[:-1], data[:64], data[:64] + data[68:], data[:80] + data[84:]):
            with self.assertRaises(ValueError):
                rich_entries(bad)
        with self.assertRaisesRegex(ValueError, 'checksum'):
            rich_entries(b'x' + data[1:])

    def test_unwind_ranges(self):
        image = FakeImage([(10, 20), (20, 25), (30, 40)], [0, 4, 3])
        summary = unwind_ranges(image, 0x100, 36, around=20)
        self.assertEqual(summary['chained'], 1)
        self.assertEqual(summary['both'], 1)
        self.assertEqual([r['contains'] for r in summary['nearby']], [False, True, False])
        gap = unwind_ranges(image, 0x100, 36, around=25)
        self.assertFalse(any(r['contains'] for r in gap['nearby']))

    def test_broken_unwind_data(self):
        with self.assertRaisesRegex(ValueError, 'directory'):
            unwind_ranges(FakeImage([], []), 0x100, 11)
        with self.assertRaisesRegex(ValueError, 'range'):
            unwind_ranges(FakeImage([(5, 10), (9, 15)], [0, 0]), 0x100, 24)
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            unwind_ranges(FakeImage([(5, 10)], [5]), 0x100, 12)
