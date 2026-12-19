from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import match
import probe


class CompilerProbe(unittest.TestCase):
    def test_isolated_variants(self):
        for arch, version in [('x86', '16.0.40219.1'), ('x86', '19.52.37032.0'),
                              ('x64', '19.52.37032.0')]:
            expected = match.flags_for(arch, version).copy()
            variants = dict(probe.trials(arch, version))
            self.assertEqual('/arch:IA32' in expected, arch == 'x86' and version.startswith('19.'))
            self.assertEqual(expected, match.flags_for(arch, version))
            self.assertEqual(expected, variants.pop('baseline'))
            for label, flags in variants.items():
                with self.subTest(arch=arch, option=label):
                    self.assertIn('/Gy', flags)
                    self.assertLessEqual(len(set(flags)-set(expected)), 1)
                    self.assertLessEqual(len(set(expected)-set(flags)), 1)
                    self.assertNotEqual(flags, expected)
            self.assertEqual('/Oy' in variants, arch == 'x86')
            self.assertEqual('/arch:SSE2' in variants, arch == 'x86')

    def test_wrong_image_precedes_compiler(self):
        with patch.object(match, 'compiler') as compiler:
            with self.assertRaisesRegex(ValueError, 'wrong image'):
                probe.run('original', Path(__file__), None)
            compiler.assert_not_called()
