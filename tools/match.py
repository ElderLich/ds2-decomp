"""Recompile C++ and compare complete function sections to a locally held PE."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build'
MACHINES = {'x86': 0x14C, 'x64': 0x8664}
FLAGS = ['/nologo', '/c', '/O2', '/Gy', '/GS-', '/Zl', '/GR-', '/Oy-']


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest(target):
    spec = json.loads((BUILD / 'targets.json').read_text('utf8'))[target]
    raw = (BUILD / (target + '.tsv')).read_bytes()
    require(sha(raw) == spec['index_sha256'], 'inventory fingerprint differs')
    index = {}
    last = -1
    end = 0
    for line in raw.decode('ascii').splitlines():
        p, size, kind = line.split('\t')
        rva, n = int(p, 16), int(size)
        require(rva > last and n > 0, 'bad inventory order or extent')
        require(kind in ('lib','thunk','outside','split','candidate','review'), 'unknown class')
        if kind == 'candidate':
            require(rva >= end, 'overlapping candidates')
            end = rva + n
        index[rva] = n, kind
        last = rva
    assigned = set()
    for u in spec['units']:
        f = ROOT / u['source']
        require(f.resolve().parent == ROOT / 'src' and f.suffix == '.cpp' and f.is_file()
                and not f.is_symlink(), 'invalid translation unit')
        names = set()
        for row in u['functions']:
            r = int(row['rva'], 16)
            require(r in index and r not in assigned, 'unknown or duplicate address')
            require(row['symbol'] not in names, 'duplicate symbol in unit')
            require(row['status'] in ('work','exact','review'), 'bad status')
            require(index[r][1] == ('review' if row['status']=='review' else 'candidate'),
                    'unreviewed or excluded span')
            names.add(row['symbol'])
            assigned.add(r)
    return spec, index


class Image:
    def __init__(self, path, spec):
        self.b = b = Path(path).read_bytes()
        require(len(b) == spec['bytes'] and sha(b) == spec['sha256'], 'wrong image for target')
        self.base = int(spec['base'], 16)
        p = struct.unpack_from('<I', b, 60)[0]
        require(b[:2] == b'MZ' and b[p:p+4] == b'PE\0\0', 'invalid PE')
        machine, count, _, _, _, opt, _ = struct.unpack_from('<HHIIIHH', b, p+4)
        require(machine == MACHINES[spec['arch']], 'PE architecture mismatch')
        is64 = spec['arch'] == 'x64'
        self.width = 8 if is64 else 4
        require(struct.unpack_from('<H', b, p+24)[0] == (523 if is64 else 267), 'PE format')
        base = struct.unpack_from('<Q' if is64 else '<I', b, p+(48 if is64 else 52))[0]
        require(base == self.base, 'unexpected load address')
        self.regions = []
        for i in range(count):
            s = p + 24 + opt + 40*i
            vs, start, size, raw = struct.unpack_from('<4I', b, s+8)
            self.regions.append((start, min(vs, size), raw, b[s:s+8].rstrip(b'\0')))

    def at(self, rva, length, code=False):
        for start, n, raw, name in self.regions:
            pos = rva - start
            if 0 <= pos and pos + length <= n and (not code or name == b'.text'):
                block = self.b[raw+pos:raw+pos+length]
                require(len(block) == length, 'truncated image')
                return block
        raise ValueError('span outside backed PE region')

    def check_slot(self, row):
        if 'vt' in row:
            ptr = self.at(int(row['vt'], 16) + self.width*row['slot'], self.width)
            require(int.from_bytes(ptr, 'little') == self.base + int(row['rva'], 16),
                    'virtual slot does not resolve to the requested entry')


def functions(path, arch):
    """Support regular MSVC COFF with a single public function per code COMDAT."""
    b = Path(path).read_bytes()
    cpu, count, _, sym, num, opt, _ = struct.unpack_from('<HHIIIHH', b)
    require(cpu == MACHINES[arch] and not opt, 'wrong COFF architecture or format')
    tab = sym + num*18
    require(20+count*40 <= sym and tab+4 <= len(b), 'bad COFF offsets')
    length = struct.unpack_from('<I', b, tab)[0]
    require(tab+length <= len(b), 'invalid string table')
    sections = {}
    results = {}
    i = 0
    while i < num:
        short, value, sid, kind, vis, extra = struct.unpack_from('<8sIhHBB', b, sym+i*18)
        i += extra+1
        require(i <= num, 'invalid auxiliary count')
        if kind != 0x20 or vis != 2 or sid <= 0:
            continue
        require(sid <= count and sid not in sections and not value, 'shared or partial code section')
        if short[:4] == bytes(4):
            k = struct.unpack_from('<I', short, 4)[0]
            require(4 <= k < length, 'bad symbol name')
            short = b[tab+k:b.index(b'\0', tab+k, tab+length)]
        # Unit manifests intentionally disallow overloads with the same stem.
        full = short.rstrip(b'\0').decode('ascii')
        key = full.lstrip('?').split('@@')[0]
        require(key not in results, 'ambiguous symbol ' + key)
        h = 20 + 40*(sid-1)
        n, raw, _, _, reloc, _, flags = struct.unpack_from('<4I2HI', b, h+16)
        require(flags & 0x20 and flags & 0x1000 and not flags & 0x1000000, 'expected code COMDAT')
        require(0 < n and raw >= 20 + count*40 and raw+n <= sym, 'invalid section range')
        sections[sid] = key
        results[key] = (b[raw:raw+n], reloc)
    return results


def compiler(arch, override):
    if override:
        return Path(override).resolve(strict=True)
    env = os.getenv('DS2_CL_' + arch.upper())
    if env:
        return Path(env).resolve(strict=True)
    helper = Path(os.environ.get('ProgramFiles(x86)', '')) / 'Microsoft Visual Studio/Installer/vswhere.exe'
    if helper.is_file():
        pattern = 'VC/Tools/MSVC/**/bin/Hostx64/' + arch + '/cl.exe'
        found = subprocess.check_output([str(helper), '-latest', '-products', '*',
                   '-find', pattern, '-utf8'], encoding='utf8').strip().splitlines()
        if found:
            return Path(sorted(found)[-1]).resolve(strict=True)
    result = shutil.which('cl.exe')
    require(result, 'supply --cl with an MSVC compiler for ' + arch)
    return Path(result)


def compare(code, relocations, desired):
    # Never mask differences. A relocation requires a reviewed binding scheme.
    if relocations:
        return 'relocations'
    if len(code) != len(desired):
        return 'length'
    return 'exact' if code == desired else 'different'


def run(target, image_path, cl=None):
    spec, index = manifest(target)
    image = Image(image_path, spec)
    arch = spec['arch']
    exe = compiler(arch, cl)
    args = FLAGS + (['/arch:IA32'] if arch == 'x86' else [])
    env = {k:v for k,v in os.environ.items() if k.upper() not in ('CL', '_CL_')}
    rows = []
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        for unit in spec['units']:
            source = ROOT / unit['source']
            obj = folder / 'unit.obj'
            subprocess.run([str(exe), *args, '/Fo'+str(obj), str(source)],
                           cwd=folder, env=env, check=True, stdout=subprocess.DEVNULL)
            obj_symbols = functions(obj, arch)
            require(set(obj_symbols) == {x['symbol'] for x in unit['functions']},
                    'missing or unexpected function in ' + unit['source'])
            for row in unit['functions']:
                rva = int(row['rva'], 16)
                size, kind = index[rva]
                image.check_slot(row)
                code, reloc = obj_symbols[row['symbol']]
                result = 'review' if kind == 'review' else compare(code, reloc, image.at(rva, size, True))
                rows.append(dict(rva=row['rva'], status=result, size=size, compiled=len(code),
                                 symbol=row['symbol'], source=unit['source']))
                print(f"{row['rva']:>10}  {result:<12} {len(code):3}/{size:<3}  {row['symbol']}")
    return dict(target=target, sha256=spec['sha256'], compiler_sha256=sha(exe.read_bytes()),
                flags=args, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=['original','scholar'])
    parser.add_argument('--image', required=True, type=Path)
    parser.add_argument('--cl')
    parser.add_argument('--report', type=Path, help='Write a new metadata-only JSON report')
    args = parser.parse_args()
    report = run(args.target, args.image, args.cl)
    spec, _ = manifest(args.target)
    expected = {r['rva'] for u in spec['units'] for r in u['functions'] if r['status']=='exact'}
    got = {r['rva'] for r in report['rows'] if r['status']=='exact'}
    print(len(got), 'exact functions,', sum(r['size'] for r in report['rows'] if r['status']=='exact'),
          'verified bytes')
    if args.report:
        with args.report.open('x', encoding='utf8') as fp:
            json.dump(report, fp, indent=2)
            fp.write('\n')
    require(not expected-got, 'regression at ' + ', '.join(sorted(expected-got)))
    if got-expected:
        print('New exact candidates for review:', sorted(got-expected))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, struct.error, subprocess.CalledProcessError) as e:
        sys.exit(str(e))
