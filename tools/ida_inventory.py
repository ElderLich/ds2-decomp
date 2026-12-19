"""Export address metadata from an IDA database copy to a new private JSON file."""
import json
import os
from pathlib import Path
import traceback

import ida_auto
import ida_funcs
import ida_nalt
import ida_pro
import ida_segment
import idautils


def export():
    output = Path(os.environ['DS2_INVENTORY_OUT'])
    if not output.is_absolute() or output.suffix.lower() != '.json':
        raise ValueError('Set DS2_INVENTORY_OUT to a new absolute JSON path outside the repository')
    if output.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError('Keep exports outside the repository')
    ida_auto.auto_wait()
    fingerprint = ida_nalt.retrieve_input_file_sha256()
    if not fingerprint or len(fingerprint) != 32:
        raise ValueError('Missing database input fingerprint')
    base = ida_nalt.get_imagebase()
    rows = []
    for address in idautils.Functions():
        segment = ida_segment.getseg(address)
        if not segment or not segment.perm & ida_segment.SEGPERM_EXEC:
            continue
        fn = ida_funcs.get_func(address)
        chunks = len(list(idautils.Chunks(address)))
        if fn is None or fn.start_ea != address or not chunks:
            continue
        if fn.flags & ida_funcs.FUNC_LIB:
            kind = 'lib'
        elif fn.flags & ida_funcs.FUNC_THUNK:
            kind = 'thunk'
        else:
            kind = 'candidate' if chunks == 1 else 'split'
        rows.append([address-base, fn.end_ea-address, kind, chunks])
    with output.open('x', encoding='utf8') as stream:
        json.dump(dict(base=base, sha256=fingerprint.hex(), rows=rows), stream, separators=(',', ':'))
    print('Exported', len(rows), 'main chunks')


if __name__ == '__main__':
    try:
        export()
    except Exception:
        traceback.print_exc()
        ida_pro.qexit(1)
    else:
        ida_pro.qexit(0)
