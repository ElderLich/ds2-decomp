import copy
import json
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import audit
import match


class Boundaries(unittest.TestCase):
    def test_interior_and_aliases(self):
        index = {16: (20, 'candidate'), 36: (4, 'split'), 40: (9, 'invalid'),
                 48: (2, 'candidate'), 64: (9, 'review')}
        targets = {1, 16, 20, 25, 36, 37, 40, 48, 50, 72}
        self.assertEqual(audit.conflicts(index, targets), {16, 64})
        kinds = {r: kind for r, kind, start in audit.classify(index, targets)}
        self.assertEqual([kinds[x] for x in (1, 16, 36, 37, 40, 48, 50)],
                         ['gap', 'candidate', 'split', 'interior', 'gap', 'candidate', 'gap'])

    def test_pointer_relocations(self):
        block = struct.pack('<II4H', 0x3000, 16, 0x3024, 0xA040, 0x1000, 0)
        self.assertEqual(list(audit.relocation_sites(block, 4)), [0x3024])
        self.assertEqual(list(audit.relocation_sites(block, 8)), [0x3040])
        for bad in [block[:-1], block[:4], bytes(8), block + bytes(8)]:
            with self.assertRaises(ValueError):
                list(audit.relocation_sites(bad, 4))

    def test_private_export(self):
        image = type('Fixture', (), dict(base=0x400000, primary=(16, 64, 0, b'.text')))()
        export = dict(base=image.base, sha256='fixture', rows=[
            [16, 16, 'candidate', 1], [32, 12, 'candidate', 1],
            [48, 16, 'split', 2], [96, 4, 'lib', 1]])
        spec = dict(sha256='fixture')
        with patch.object(audit, 'boundaries', return_value={'manual': {'0x28': 4},
                                                            'invalid': {'0x20': 12}}):
            self.assertEqual(audit.reconstruct(export, image, 'fixture', spec, [28, 40]),
                             {16: (16, 'review'), 32: (12, 'invalid'), 40: (4, 'candidate'),
                              48: (16, 'split'), 96: (4, 'outside')})
            export['rows'][0][1] += 1
            with self.assertRaisesRegex(ValueError, 'main chunks'):
                audit.reconstruct(export, image, 'fixture', spec, [])

    def test_rtti_and_primary_section(self):
        for width, base in [(4, 0x400000), (8, 0x140000000)]:
            # Synthetic sections use identical RVAs and file offsets.
            image = match.Image.__new__(match.Image)
            image.base, image.width, image.b = base, width, bytearray(2048)
            image.primary = (64, 64, 64, b'.text')
            image.regions = [image.primary, (128, 128, 128, b'.text'), (256, 1792, 256, b'.rdata')]
            ptr = '<I' if width == 4 else '<Q'
            struct.pack_into(ptr, image.b, 320-width, base+400)
            struct.pack_into(ptr, image.b, 320+width, base+64)
            struct.pack_into('<6I', image.b, 400, int(width == 8), 0, 0,
                             512 if width == 8 else base+512, 0, 400)
            struct.pack_into('<12s', image.b, 512+2*width, b'.?AVSample@@')
            row = dict(rva='0x40', vt='0x140', slot=1, owner='Sample')
            image.check_slot(row)
            with self.assertRaisesRegex(ValueError, 'owner'):
                image.check_slot(dict(row, owner='Other'))
            with self.assertRaisesRegex(ValueError, 'slot'):
                image.check_slot(dict(row, slot=2))
            self.assertEqual(image.at(128, 1), bytes(1))
            with self.assertRaisesRegex(ValueError, 'outside'):
                image.at(128, 1, code=True)


class Reports(unittest.TestCase):
    def test_diagnostics(self):
        self.assertEqual(match.diagnostics(b'ab', b'ab', 'exact'), (None, 0))
        self.assertEqual(match.diagnostics(b'abc', b'a00', 'different'), (1, 2))
        self.assertEqual(match.diagnostics(b'abc', b'ab', 'length'), (2, None))
        self.assertEqual(match.diagnostics(b'abc', b'z', 'length'), (0, None))
        self.assertEqual(match.diagnostics(b'x', b'x', 'relocations'), (None, None))

    def test_report_integrity(self):
        initial = json.loads((match.BUILD/'verified.json').read_bytes())['reports']['original']
        spec, index = match.manifest('original')
        match.validate_report(initial, 'original', spec, index)
        changes = [dict(arch='x64'), dict(flags=[]), dict(inputs={}), dict(compiler_sha256=''),
                   dict(path='unapproved'), dict(rows=[])]
        for change in changes:
            with self.assertRaises(ValueError):
                match.validate_report(dict(initial, **change), 'original', spec, index)
        for edit in [dict(compiled=1), dict(first_difference=0), dict(differing_positions=1),
                     dict(status='review'), dict(rva='0x1'), dict(extra='unapproved')]:
            report = copy.deepcopy(initial)
            next(r for r in report['rows'] if r['status'] == 'exact').update(edit)
            with self.assertRaises(ValueError):
                match.validate_report(report, 'original', spec, index)
