from pathlib import Path
import struct
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from match import Image, sha, manifest, compare, functions


class Verification(unittest.TestCase):
    def test_strict_comparison(self):
        self.assertEqual(compare(b'alpha',0,b'alpha'),'exact')
        self.assertEqual(compare(b'alpha',1,b'alpha'),'relocations')
        self.assertEqual(compare(b'alpha',0,b'alphx'),'different')
        self.assertEqual(compare(b'alpha',0,b'alpha0'),'length')

    def test_wrong_image(self):
        with self.assertRaisesRegex(ValueError,'wrong image'):
            Image(Path(__file__),manifest('original')[0])

    def test_fixtures(self):
        for arch,machine in [('x86',0x14c),('x64',0x8664)]:
            data = (struct.pack('<HHIIIHH',machine,1,0,64,1,0,0)
                    +struct.pack('<8s6I2HI',b'.text',0,0,4,60,0,0,0,0,0x1020)
                    +b'abcd'+struct.pack('<8sIhHBB',b'example',0,1,32,2,0)
                    +struct.pack('<I',4))
            with tempfile.TemporaryDirectory() as d:
                f = Path(d)/'dummy.obj'
                f.write_bytes(data)
                self.assertEqual(functions(f,arch),{'example':(b'abcd',0)})
                with self.assertRaises(ValueError):
                    functions(f,'x64' if arch=='x86' else 'x86')
                f.write_bytes(data[:-2])
                with self.assertRaises(ValueError):
                    functions(f,arch)

    def test_image_sections(self):
        for arch,base,machine in [('x86',0x400000,0x14c),('x64',0x140000000,0x8664)]:
            b = bytearray(1024)
            b[:2] = b'MZ'
            struct.pack_into('<I',b,60,128)
            struct.pack_into('<4sHHIIIHH',b,128,b'PE\0\0',machine,1,0,0,0,240,0)
            struct.pack_into('<H',b,152,523 if arch=='x64' else 267)
            if arch=='x64':
                struct.pack_into('<Q',b,176,base)
            else:
                struct.pack_into('<I',b,180,base)
            struct.pack_into('<8sIIII',b,392,b'.text',60,4096,60,512)
            b[512:516] = b'TEST'
            with tempfile.TemporaryDirectory() as d:
                f=Path(d)/'fixture'
                f.write_bytes(b)
                image=Image(f,dict(bytes=len(b),sha256=sha(b),base=hex(base),arch=arch))
                self.assertEqual(image.at(4096,4,True),b'TEST')
                with self.assertRaises(ValueError):
                    image.at(4155,2)
                with self.assertRaises(ValueError):
                    image.check_slot(dict(vt='0x1000',slot=0,rva='0x1000'))


if __name__ == '__main__':
    unittest.main()
