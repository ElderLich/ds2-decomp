from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import match
import probe


class CompilerProbe(unittest.TestCase):
    def test_isolated_variants(self):
        for arch in ('x86', 'x64'):
            expected = match.flags_for(arch).copy()
            variants = dict(probe.trials(arch))
            self.assertEqual(expected, match.flags_for(arch))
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
