"""Verify a private PS3 Network Test copy and report only structural metadata."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys
import zlib


RECORD = Path(__file__).resolve().parents[1] / 'build' / 'network-test.json'
INPUTS = ('PARAM.SFO', 'USRDIR/EBOOT.BIN', 'USRDIR/GameData.bhd',
          'USRDIR/GameData.bdt', 'USRDIR/regulation.bnd.dcx')
SMITHBOX = (50640000, 50650000)
CONTROL = 50970000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fingerprint(path):
    digest = hashlib.sha256()
    size = 0
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
            size += len(chunk)
    return {'bytes': size, 'sha256': digest.hexdigest()}


def identity(sfo, header):
    """Select public title fields. Inspect the clear wrapper and ELF headers only."""
    magic, version, keys, values, count = struct.unpack_from('<4sIIII', sfo)
    require(magic == b'\0PSF' and version == 257 and
            20 + count * 16 <= keys <= values <= len(sfo), 'unsupported PARAM.SFO')
    names = {'TITLE_ID': 'title_id', 'APP_VER': 'app_version',
             'VERSION': 'version', 'PS3_SYSTEM_VER': 'system_version'}
    result = {}
    for i in range(count):
        key, kind, size, capacity, offset = struct.unpack_from('<HHIII', sfo, 20 + 16 * i)
        start = keys + key
        name = sfo[start:sfo.index(0, start, values)].decode('ascii')
        if name in names:
            pos = values + offset
            require(names[name] not in result and kind == 0x204 and
                    0 < size <= capacity and pos + capacity <= len(sfo) and
                    sfo[pos + size - 1] == 0, 'bad title field')
            result[names[name]] = sfo[pos:pos + size - 1].decode('ascii')
    require(len(result) == len(names), 'missing title field')
    require(header[:4] == b'SCE\0', 'missing SCE header')
    elf = struct.unpack_from('>Q', header, 48)[0]
    magic, width, order, machine = struct.unpack_from('>4sBB12xH', header, elf)
    require((magic, width, order, machine) == (b'\x7fELF', 2, 2, 21), 'unexpected ELF identity')
    return dict(result, format='SCE / ELF64', architecture='PowerPC64', byte_order='big')


def entries(data, signature):
    """Read the three big-endian directory variants used by this pinned copy."""
    count, start = struct.unpack_from('>IQ', data, 12)
    stride = struct.unpack_from('>Q', data, 32)[0]
    require(data[:4] == signature and data[9] == 1 and stride in (24, 36)
            and start + count * stride <= len(data), 'unsupported directory')
    for i in range(count):
        size, offset, name = struct.unpack_from(
            '>QII' if stride == 24 else '>Q8xI4xI', data, start + i * stride + 8)
        path = data[name:data.index(0, name)].decode('cp932').replace('\\', '/')
        yield path, offset, size


def read_member(stream, offset, size):
    stream.seek(offset)
    data = stream.read(size)
    require(len(data) == size, 'short archive member')
    return data


def archive(header, stream):
    """Keep distinct paths only after checking every repeated payload for equality."""
    unique = {}
    totals = Counter()
    for path, offset, size in entries(header, b'BHF4'):
        totals[path] += 1
        if path in unique:
            require(read_member(stream, *unique[path]) == read_member(stream, offset, size),
                    'conflicting archive entries')
        else:
            unique[path] = offset, size
    esd = [p for p in totals if p.endswith('.esd')]
    stats = {'archive_entries': sum(totals.values()), 'unique_paths': len(unique),
             'repeated_paths': sum(n > 1 for n in totals.values()),
             'esd_entries': sum(totals[p] for p in esd), 'esd_paths': len(esd),
             'menu_entries': sum(n for p, n in totals.items() if p.startswith('menu/')),
             'menu_paths': sum(p.startswith('menu/') for p in totals)}
    return unique, stats


def members(data):
    """Read only the pinned DFLT regulation and EDGE menu containers in memory."""
    require(data.startswith(b'DCX\0'), 'missing DCX header')
    if data[40:44] == b'DFLT':
        binder = zlib.decompress(data[76:])
    elif data[40:44] == b'EDGE':
        count = struct.unpack_from('>I', data, 104)[0]
        base = 112 + 16 * count
        parts = []
        for i in range(count):
            offset, size, compressed = struct.unpack_from('>III', data, 116 + 16 * i)
            part = data[base + offset:base + offset + size]
            parts.append(zlib.decompress(part, -15) if compressed else part)
        binder = b''.join(parts)
    else:
        raise ValueError('unsupported DCX compression')
    require(len(binder) == struct.unpack_from('>I', data, 28)[0], 'wrong unpacked length')
    files = {}
    for path, offset, size in entries(binder, b'BND4'):
        require(path not in files and offset + size <= len(binder), 'bad member')
        files[path] = binder[offset:offset + size]
    return files


def item_rows(data):
    """Directory IDs and variable data offsets for this build's PARAM tables."""
    end = struct.unpack_from('>I', data)[0]
    count = struct.unpack_from('>H', data, 10)[0]
    directory = [struct.unpack_from('>II', data, 64 + i * 12) for i in range(count)]
    records = {}
    for i, (key, start) in enumerate(directory):
        stop = directory[i + 1][1] if i + 1 < count else end
        require(key not in records and 64 + 12 * count <= start < stop <= len(data),
                'bad PARAM directory')
        records[key] = data[start:stop]
    return records


def text_ids(data, *, visible=False):
    """Keep only IDs. A nonempty field may consist entirely of whitespace."""
    groups, count, table = struct.unpack_from('>III', data, 12)
    result = set()
    for i in range(groups):
        index, first, last = struct.unpack_from('>III', data, 28 + i * 12)
        require(first <= last and index + last - first < count, 'bad FMG range')
        for key in range(first, last + 1):
            offset = struct.unpack_from('>I', data, table + 4 * (index + key - first))[0]
            if not offset:
                continue
            while (unit := struct.unpack_from('>H', data, offset)[0]):
                if not visible or not chr(unit).isspace():
                    result.add(key)
                    break
                offset += 2
    return result


def bonfire(layout):
    """Pair the two ID ranges by left-to-right rank in their first transform."""
    start, stop = struct.unpack_from('>II', layout, 16)
    count = struct.unpack_from('>H', layout, 42)[0]
    positions = {}
    for i in range(count):
        record = start + i * 32
        key = struct.unpack_from('>I', layout, record + 20)[0]
        if key in range(3010002, 3010007) or key in range(3010016, 3010021):
            transform = struct.unpack_from('>I', layout, record + 4)[0]
            require(start + count * 32 <= transform < stop, 'bad FLO transform')
            x = struct.unpack_from('>f', layout, transform)[0]
            require(key not in positions, 'duplicate FLO id')
            positions[key] = x
    require(len(positions) == 10, 'missing FLO id')
    left = sorted(range(3010002, 3010007), key=positions.get)
    right = sorted(range(3010016, 3010021), key=positions.get)
    pairs = [list(pair) for pair in zip(left, right)]
    return {'layout_pairs': pairs, 'layout_records': count}


def smithbox(files, named):
    items = item_rows(files['ItemParam.param'])
    types = item_rows(files['ItemTypeParam.param'])
    usages = item_rows(files['ItemUsageParam.param'])
    fields = {key: struct.unpack_from('>II', row, 0x3c) for key, row in items.items()}
    require(all(t in types and u in usages for t, u in fields.values()), 'unresolved item key')
    sample = items[SMITHBOX[0]]
    peers = {key for key, row in items.items() if row[4:] == sample[4:]}
    require(peers.issuperset((*SMITHBOX, CONTROL)), 'item group changed')
    tables = ('ShopLineup', 'ItemLot', 'ItemLotWeight', 'ItemLotTicket')
    candidates = [files[name + 'Param.param'] for name in tables]
    matches = sorted(i for i in peers if any(struct.pack('>I', i) in d for d in candidates))
    lots = item_rows(files['ItemLotParam.param'])
    first_slot = {key: struct.unpack_from('>I', row, 16)[0] for key, row in lots.items()}
    kind, usage = fields[SMITHBOX[0]]
    return {'item_ids': list(SMITHBOX), 'item_rows': len(items), 'item_size': len(sample),
            'same_tail_rows': len(peers), 'type_id': kind, 'usage_id': usage,
            'type_byte_at_0x18': types[kind][0x18],
            'type_3000_rows': sum(t == 3000 for t, u in fields.values()),
            'usage_3000_rows': sum(u == 3000 for t, u in fields.values()),
            'acquisition_hits_within_group': matches,
            'english_names_within_group': sorted(peers & named),
            'lot_rows': len(lots), 'lot_0x10_item_ids': sum(i in items and i != 0
                                                            for i in first_slot.values()),
            'control_id': CONTROL,
            'control_lots_at_0x10': sorted(k for k, v in first_slot.items() if v == CONTROL)}


def measure(root, expected):
    fingerprints = {}
    for name in INPUTS:
        current = fingerprint(root / name)
        require(current == expected.get(name), 'unsupported fingerprint for ' + name)
        fingerprints[name] = current
    with (root / 'USRDIR/EBOOT.BIN').open('rb') as exe:
        info = identity((root / 'PARAM.SFO').read_bytes(), exe.read(256))
    with (root / 'USRDIR/GameData.bdt').open('rb') as stream:
        index, inventory = archive((root / 'USRDIR/GameData.bhd').read_bytes(), stream)
        menu = members(read_member(stream, *index['menu/03.febnd.dcx']))
        layout = bonfire(menu['l03_01_Bonfire.flo'])
        layout['locales'] = {}
        selected = set(range(10100, 10105)) | set(range(19000, 19005))
        for language in ('English', 'Japanese'):
            table = read_member(stream, *index[f'menu/Text/{language}/bofire.fmg'])
            present = text_ids(table) & selected
            visible = text_ids(table, visible=True) & selected
            layout['locales'][language] = dict(visible=sorted(visible),
                                                whitespace=sorted(present - visible))
        named = text_ids(read_member(stream, *index['menu/Text/English/ItemName.fmg']))
    regulation = members((root / 'USRDIR/regulation.bnd.dcx').read_bytes())
    inventory['regulation_entries'] = len(regulation)
    inventory['unit_test_rows'] = len(item_rows(regulation['UnitTestParam.param']))
    return {'schema': 1, 'target': 'network-test-ps3', **info, 'files': fingerprints,
            'inventory': inventory, 'bonfire': layout, 'smithbox': smithbox(regulation, named)}


def check_pc(image, table, entry, size, pairs):
    """Test literal presence in a PC file and a virtual method, without awarding credit."""
    image.check_slot({'vt': hex(table), 'slot': 41, 'rva': hex(entry),
                      'owner': 'FeGroupTestBonfireTop'})
    block = image.at(entry, size, True)
    for position, pair in enumerate(pairs, 1):
        for key in pair:
            literal = struct.pack('<I', key)
            expected = 0 if position == 2 else 1
            require(block.count(literal) == expected and image.b.count(literal) == expected,
                    'unexpected layout ID count')
    for base in (10100, 19000):
        for key in range(base, base + 5):
            require(block.count(struct.pack('<I', key)) == (key != base + 1),
                    'unexpected text ID count')


def compare_pc(target, path, pairs):
    import match
    spec, index = match.manifest(target)
    table, entry = ((0xd54ecc, 0x142780) if target == 'original' else (0x10ba4b8, 0xd1900))
    size, kind = index[entry]
    require(kind == 'candidate', 'top method needs boundary review')
    check_pc(match.Image(path, spec), table, entry, size, pairs)
    print(target + ' confirmed layout positions 1, 3, 4 and 5 as literals in slot 41.'
          ' Neither position 2 literal occurs anywhere in this file.', file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Private copy containing PARAM.SFO and USRDIR')
    parser.add_argument('--original', type=Path, help='Also check the pinned x86 image')
    parser.add_argument('--scholar', type=Path, help='Also check the pinned x64 image')
    args = parser.parse_args()
    expected = json.loads(RECORD.read_text(encoding='utf-8'))
    actual = measure(args.root, expected['files'])
    require(actual == expected, 'metadata does not match the reviewed record')
    for target, path in [('original', args.original), ('scholar', args.scholar)]:
        if path is not None:
            compare_pc(target, path, actual['bonfire']['layout_pairs'])
    print(json.dumps(actual, indent=2))


if __name__ == '__main__':
    try:
        main()
    except OSError:
        sys.exit('Unable to read a required file. Check --root and the metadata record.')
    except (ValueError, KeyError, IndexError, struct.error, zlib.error) as error:
        sys.exit(str(error))
