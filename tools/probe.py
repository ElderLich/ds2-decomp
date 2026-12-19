"""Explore one change at a time to the compiler recipe. These trials cannot award credit."""
import argparse
from collections import Counter
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import match


def trials(arch, version):
    baseline = match.flags_for(arch, version)
    yield 'baseline', baseline
    for old, new in [('/O2', '/O1'), ('/O2', '/Ox'), ('/GR-', '/GR'), ('/GS-', '/GS')]:
        flags = baseline.copy()
        flags[flags.index(old)] = new
        yield new, flags
    for option in ['/Os', '/Ob0', '/EHsc']:
        yield option, baseline + [option]
    if arch == 'x86':
        yield '/Oy', ['/Oy' if f == '/Oy-' else f for f in baseline]
        yield '/arch:SSE2', [f for f in baseline if f != '/arch:IA32'] + ['/arch:SSE2']
    else:
        yield 'remove /Oy-', [f for f in baseline if f != '/Oy-']


def trial(spec, image, index, compiler, flags):
    """Reuse the strict COFF and image checks, keeping every trial outside the report format."""
    outcomes = {}
    env = {k: v for k, v in os.environ.items() if k.upper() not in ('CL', '_CL_')}
    with tempfile.TemporaryDirectory() as temp:
        for i, unit in enumerate(spec['units']):
            obj = Path(temp) / f'probe{i}.obj'
            source = match.ROOT / unit['source']
            run = subprocess.run([str(compiler), *flags, '/Fo'+str(obj), str(source)],
                                 cwd=temp, env=env, capture_output=True)
            match.require(run.returncode == 0, 'compile failed for ' + unit['source'])
            match.require(b'D9002' not in run.stdout + run.stderr, 'compiler ignored an option')
            symbols = match.functions(obj, spec['arch'])
            match.require(set(symbols) == {f['symbol'] for f in unit['functions']},
                          'unexpected symbol set in ' + unit['source'])
            for row in unit['functions']:
                rva = int(row['rva'], 16)
                size, kind = index[rva]
                if kind == 'candidate':
                    code, reloc = symbols[row['symbol']]
                    desired = image.at(rva, size, True)
                    outcomes[row['rva']] = match.compare(code, reloc, desired)
    return outcomes


def run(target, path, cl):
    spec, index = match.manifest(target)
    image = match.Image(path, spec)
    approved = set()
    for unit in spec['units']:
        for row in unit['functions']:
            image.check_slot(row)
            if row['status'] == 'exact':
                approved.add(row['rva'])
    exe = match.compiler(spec['arch'], cl)
    print('Exploratory only. No verification report is produced.')
    print(target, spec['arch'], spec['sha256'])
    identity = match.toolchain(exe)
    for k, v in identity.items():
        print(k, v)
    inputs = match.input_hashes()
    version = identity['compiler_version']
    print('Each change is relative to', *match.flags_for(spec['arch'], version))
    for label, flags in trials(spec['arch'], version):
        results = trial(spec, image, index, exe, flags)
        match.require(match.input_hashes() == inputs, 'source changed during probe')
        hits = {r for r, status in results.items() if status == 'exact'}
        delta = ['+'+r for r in sorted(hits-approved)] + ['-'+r for r in sorted(approved-hits)]
        print(f'{label:<14}', dict(Counter(results.values())), 'vs manifest', *(delta or ['unchanged']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=['original', 'scholar'])
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--cl', help='Path to a trusted local MSVC compiler for this target')
    args = parser.parse_args()
    try:
        run(args.target, args.image, args.cl)
    except (ValueError, KeyError, OSError) as error:
        sys.exit(str(error))
