"""Recompile C++ and compare complete function sections to a locally held PE."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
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


def input_hashes():
    files = sorted((ROOT / 'src').glob('*.cpp')) + [
        ROOT / 'tools/match.py', BUILD / 'targets.json', BUILD / 'boundaries.json']
    return {f.relative_to(ROOT).as_posix(): sha(f.read_bytes()) for f in files}


def flags_for(arch, version):
    # VC10 defaults to the legacy x86 ISA and diagnoses /arch:IA32 as D9002.
    return FLAGS + (['/arch:IA32'] if arch == 'x86' and not version.startswith('16.') else [])


def boundaries(target):
    return json.loads((BUILD / 'boundaries.json').read_bytes())[target]


def manual_rvas(target):
    return {int(r, 16) for r in boundaries(target)['manual']}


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
        require(kind in ('lib','thunk','outside','split','candidate','review','invalid'), 'unknown class')
        if kind == 'candidate':
            require(rva >= end, 'overlapping candidates')
            end = rva + n
        index[rva] = n, kind
        last = rva
    assigned = set()
    sources = set()
    for u in spec['units']:
        f = ROOT / u['source']
        require(re.fullmatch(r'src/[A-Za-z0-9_-]+\.cpp', u['source'])
                and f.resolve().parent == ROOT / 'src' and f.is_file()
                and not f.is_symlink(), 'invalid translation unit')
        require(f not in sources and u['functions'], 'duplicate or empty unit')
        sources.add(f)
        names = set()
        for row in u['functions']:
            r = int(row['rva'], 16)
            require(r in index and r not in assigned, 'unknown or duplicate address')
            require(row['symbol'] not in names, 'duplicate symbol in unit')
            require(row['status'] in ('work','exact','review'), 'bad status')
            if 'vt' in row or 'slot' in row:
                require('vt' in row and type(row.get('slot')) is int and row['slot'] >= 0
                        and row.get('owner'), 'incomplete virtual binding')
            require(index[r][1] == ('review' if row['status']=='review' else 'candidate'),
                    'unreviewed or excluded span')
            names.add(row['symbol'])
            assigned.add(r)
    corrections = boundaries(target)
    require({hex(r): n for r, (n, kind) in index.items() if kind == 'invalid'}
            == corrections['invalid'], 'unrecorded invalid boundary')
    virtual = {int(r['rva'], 16) for u in spec['units'] for r in u['functions'] if 'vt' in r}
    for rva, n in corrections['manual'].items():
        address = int(rva, 16)
        require(address in virtual and index[address] == (n, 'candidate'),
                'manual boundary needs a matching virtual binding and extent')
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
        # A PE may contain a second section with the same name.
        self.primary = next((region for region in self.regions if region[3] == b'.text'), None)
        require(self.primary is not None, 'missing primary code section')

    def at(self, rva, length, code=False):
        require(length > 0, 'invalid read length')
        for start, n, raw, name in ([self.primary] if code else self.regions):
            pos = rva - start
            if 0 <= pos and pos + length <= n:
                block = self.b[raw+pos:raw+pos+length]
                require(len(block) == length, 'truncated image')
                return block
        raise ValueError('span outside backed PE region')

    def owner_name(self, vt):
        """Read the MSVC complete object locator before the first virtual slot."""
        col = int.from_bytes(self.at(vt-self.width, self.width), 'little') - self.base
        signature, _, _, desc, _ = struct.unpack('<5I', self.at(col, 20))
        if self.width == 8:
            require(signature == 1 and int.from_bytes(self.at(col+20, 4), 'little') == col,
                    'invalid image-relative object locator')
        else:
            require(signature == 0, 'invalid absolute object locator')
            desc -= self.base
        name = self.at(desc+2*self.width, 256).partition(b'\0')[0]
        require(name.startswith((b'.?AV', b'.?AU')) and name.endswith(b'@@'), 'unsupported RTTI name')
        return name[4:-2].decode('ascii')

    def check_slot(self, row):
        if 'vt' in row:
            vt = int(row['vt'], 16)
            ptr = self.at(vt + self.width*row['slot'], self.width)
            require(int.from_bytes(ptr, 'little') == self.base + int(row['rva'], 16),
                    'virtual slot does not resolve to the requested entry')
            require(self.owner_name(vt) == row['owner'], 'virtual table owner mismatch')


def functions(path, arch):
    """Support regular MSVC COFF with a single public function per code COMDAT."""
    b = Path(path).read_bytes()
    cpu, count, _, sym, num, opt, _ = struct.unpack_from('<HHIIIHH', b)
    require(cpu == MACHINES[arch] and not opt, 'wrong COFF architecture or format')
    tab = sym + num*18
    require(20+count*40 <= sym and tab+4 <= len(b), 'bad COFF offsets')
    length = struct.unpack_from('<I', b, tab)[0]
    require(4 <= length and tab+length <= len(b), 'invalid string table')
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
        require(all(raw+n <= a or raw >= end for a, end in sections.values()),
                'overlapping code sections')
        sections[sid] = raw, raw+n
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


def diagnostics(code, desired, status):
    """Zero-based first differing position, plus a count only for equal lengths."""
    if status in ('review', 'relocations'):
        return None, None
    unequal = [i for i, (left, right) in enumerate(zip(code, desired)) if left != right]
    if len(code) != len(desired):
        return (unequal[0] if unequal else min(len(code), len(desired))), None
    return (unequal[0] if unequal else None), len(unequal)


def toolchain(exe):
    # Read the fixed file version, independent of OS locale and directory name.
    driver = exe.read_bytes()
    marker = struct.pack('<II', 0xFEEF04BD, 0x10000)
    require(driver.count(marker) == 1, 'cannot identify compiler file version')
    minor, major, revision, build = struct.unpack_from('<4H', driver, driver.index(marker)+8)
    return dict(compiler_version=f'{major}.{minor}.{build}.{revision}',
                compiler_sha256=sha(driver), frontend_sha256=sha((exe.parent/'c1xx.dll').read_bytes()),
                backend_sha256=sha((exe.parent/'c2.dll').read_bytes()))


def validate_report(report, key, spec, index):
    """Fail closed on stale, internally inconsistent or unexpected public data."""
    digests = {'compiler_sha256', 'frontend_sha256', 'backend_sha256'}
    require(set(report) == digests | {'target', 'sha256', 'arch', 'inputs', 'compiler_version',
                                     'flags', 'rows'}, 'unexpected report fields')
    require((report['target'], report['arch'], report['sha256']) ==
            (key, spec['arch'], spec['sha256']), 'wrong target report')
    require(report['inputs'] == input_hashes(), 'stale report inputs')
    require(re.fullmatch(r'\d+(?:\.\d+){3}', report['compiler_version']) and
            all(re.fullmatch('[0-9a-f]{64}', report[d]) for d in digests), 'bad compiler identity')
    require(report['flags'] == flags_for(spec['arch'], report['compiler_version']),
            'unexpected compiler flags')
    assigned = [(u['source'], r) for u in spec['units'] for r in u['functions']]
    require(len(report['rows']) == len(assigned), 'report row count')
    for (source, row), result in zip(assigned, report['rows'], strict=True):
        require(set(result) == {'source','symbol','rva','status','size','compiled',
                                'first_difference','differing_positions'}, 'unexpected row fields')
        size, kind = index[int(row['rva'], 16)]
        require((source, row['symbol'], row['rva'], size) ==
                (result['source'], result['symbol'], result['rva'], result['size']), 'stale results')
        status, n = result['status'], result['compiled']
        first, count = result['first_difference'], result['differing_positions']
        require(type(n) is int and n > 0 and type(result['size']) is int, 'invalid size')
        require((status == 'review') == (kind == 'review'), 'boundary class changed')
        if status in ('review', 'relocations'):
            valid = first is None and count is None
        elif status == 'length':
            valid = n != size and type(first) is int and 0 <= first <= min(n, size) and count is None
        elif status == 'different':
            valid = (n == size and type(first) is int and type(count) is int
                     and 0 <= first < size and 0 < count <= size-first)
        else:
            valid = status == 'exact' and n == size and first is None and type(count) is int and count == 0
        require(valid, 'inconsistent comparison at ' + row['rva'])


def run(target, image_path, cl=None):
    inputs = input_hashes()
    spec, index = manifest(target)
    image = Image(image_path, spec)
    arch = spec['arch']
    exe = compiler(arch, cl)
    identity = toolchain(exe)
    args = flags_for(arch, identity['compiler_version'])
    print(arch, 'MSVC', identity['compiler_version'], *args)
    env = {k:v for k,v in os.environ.items() if k.upper() not in ('CL', '_CL_')}
    rows = []
    with tempfile.TemporaryDirectory() as td:
        folder = Path(td)
        for i, unit in enumerate(spec['units']):
            source = ROOT / unit['source']
            obj = folder / f'unit{i}.obj'
            result = subprocess.run([str(exe), *args, '/Fo'+str(obj), str(source)],
                                    cwd=folder, env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT)
            if result.returncode or b'D9002' in result.stdout:
                raise ValueError('compile failed or option ignored: ' +
                                 result.stdout.decode(errors='replace'))
            if result.stdout.strip():
                print(result.stdout.decode(errors='replace').strip())
            obj_symbols = functions(obj, arch)
            require(set(obj_symbols) == {x['symbol'] for x in unit['functions']},
                    'missing or unexpected function in ' + unit['source'])
            for row in unit['functions']:
                rva = int(row['rva'], 16)
                size, kind = index[rva]
                image.check_slot(row)
                code, reloc = obj_symbols[row['symbol']]
                desired = image.at(rva, size, True)
                result = 'review' if kind == 'review' else compare(code, reloc, desired)
                first, different = diagnostics(code, desired, result)
                rows.append(dict(rva=row['rva'], status=result, size=size, compiled=len(code),
                                 first_difference=first, differing_positions=different,
                                 symbol=row['symbol'], source=unit['source']))
                print(f"{row['rva']:>10}  {result:<12} {len(code):3}/{size:<3}  {row['symbol']}")
    report = dict(target=target, sha256=spec['sha256'], arch=arch, inputs=inputs,
                  flags=args, rows=rows, **identity)
    validate_report(report, target, spec, index)
    return report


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
