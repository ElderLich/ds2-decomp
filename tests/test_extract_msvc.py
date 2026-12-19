"""Verify local setup safeguards with synthetic files only."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import extract_msvc as setup


class PrivateToolchains(unittest.TestCase):
    def test_components(self):
        for files in [setup.VC10, setup.VC11 | setup.VC11_RES]:
            self.assertEqual(len(set(files.values())), 6)
            for name in files.values():
                self.assertFalse(Path(name).is_absolute())
                self.assertNotIn('..', Path(name).parts)
            self.assertTrue({'cl.exe', 'c1xx.dll', 'c2.dll', '1033/clui.dll'} <= set(files.values()))

    @patch.object(setup.sys, 'platform', 'win32')
    @patch.object(setup.subprocess, 'run')
    def test_destinations_and_wrong_package(self, run):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / 'fixture'
            package.write_text('Synthetic input')
            checkout = root / 'example'
            (checkout / '.git').mkdir(parents=True)
            for target, reason in [(root, 'must be new'), (checkout / 'output', 'repository'),
                                   (root / 'output', 'SHA-256')]:
                with self.assertRaisesRegex(ValueError, reason):
                    setup.extract('vc10', [package], target, package)
            self.assertEqual(set(root.iterdir()), {checkout, package})
        run.assert_not_called()

    @patch.object(setup, 'microsoft_signed', side_effect=ValueError('unsigned'))
    def test_valid_hash_still_requires_signature(self, signed):
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / 'fixture'
            package.write_bytes(b'')
            with self.assertRaisesRegex(ValueError, 'unsigned'):
                setup.verify(package, setup.hashlib.sha256(b'').hexdigest())
            signed.assert_called_once_with(package)
