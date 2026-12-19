# Counting functions and bytes

The project measures verified code at distinct addresses in two pinned Windows images. Each has its own image base, input SHA-256, inventory fingerprint and compiled reports. The original executable's timestamp is consistent with the March archive date. Its retail identity is unresolved.

The [PS3 Network Test](research/network-test.md) has its own five-file identity, archive measurements and research findings. Its PowerPC64 executable lacks a verified code inventory. The Windows comparison tools cannot score this target. Archive entries, parameter records and menu positions never enter a function or byte denominator.

## Inventory reconciliation

| Measurement | Original x86 | Scholar x64 |
|---|---:|---:|
| IDA 9.2 entries in executable segments | 68,547 | 98,560 |
| Supplemental entry points | 0 | 13 |
| Total inventory records | 68,547 | 98,573 |
| Candidate spans | 60,813 | 89,779 |
| Candidate bytes | 10,316,342 | 16,270,613 |
| Held for boundary review | 5 | 756 |
| Bytes in held spans | 337 | 13,096 |
| Rejected boundaries retained for audit | 0 | 1 |

A candidate is a contiguous main chunk in the first file-backed `.text` section. Split functions, recognized library routines, thunks, ranges outside that section, disputed spans and rejected entries stay outside the denominator. The two TSV files keep these rows so that researchers can recover the original decisions. Unknown runtime, compiler and middleware code can remain in the candidates. Small shared bodies earn credit once per address, regardless of how many classes reference them.

[Initial checkpoint](https://github.com/ElderLich/ds2-decomp/commit/9a54373) counts were 60,818 original and 90,522 Scholar candidates. One proposed Scholar start and its virtual entry were under review. The [boundary record](build/boundaries.json) now rejects the old start at `0x140447` and admits the five-byte leaf at `0x140450` after [independent corroboration](research/static-analysis.md). The other 12 added Scholar leaves occupy previously empty gaps and contribute 84 bytes, including the [12-byte menu check](research/static-analysis.md#level-up-and-spell-selection-menus). The audit separately moved five original and 756 Scholar spans to review. These changes explain the denominator shifts independently of matching progress.

## Virtual-entry audit

Run these commands on your own copies. The checks parse PE sections, MSVC RTTI and the base relocation directory. They never run a game or alter the inventory.

~~~powershell
python -B tools/audit.py original --image $env:DS2_ORIGINAL --examples 10
python -B tools/audit.py scholar --image $env:DS2_SCHOLAR --examples 10
~~~

| Observation | Original x86 | Scholar x64 |
|---|---:|---:|
| Table runs with a recognized complete object locator | 4,713 | 5,383 |
| Virtual slots in these runs | 46,918 | 53,749 |
| Distinct targets | 16,765 | 30,373 |
| Targets inside another recorded span | 6 | 769 |
| Targets in unindexed gaps | 31 | 9,882 |

The scanner follows contiguous relocated pointers into primary code after a relocated RTTI locator. Requiring relocations filters out stray words that resemble pointers. A run can still include adjacent data, and an interior target can represent shared code. Treat these numbers as leads. Only candidate spans containing a different virtual entry move to review. Multiple entries can land inside one span. On Scholar another eight interior targets fall in ranges already excluded as thunks or split functions.

All five original conflicts combine an adjustor thunk with a distinct implementation. At `0x20cb20` and `0x20cb30`, for example, two entry points adjust the object pointer by different amounts and jump to `0x20cb40`. The current inventory records one 85-byte span. Verify individual ends and subobject offsets before proposing any split. All 756 held Scholar starts are unaligned to 16 bytes. Alignment alone cannot settle their boundaries.

### Reproduce the inventory with IDA

This optional step requires IDA 9.2 and a private copy of an analyzed database. Use an isolated directory and set `DS2_INVENTORY_OUT` to a new absolute JSON path outside the checkout. Run [ida_inventory.py](tools/ida_inventory.py) with IDA's batch script option on the **duplicate database**. The script exits IDA on completion. It exports the input SHA-256, base and rows of RVA, main-chunk length, classification and chunk count. Do not upload the database or export.

~~~powershell
python -B tools/audit.py original --image $env:DS2_ORIGINAL --export $env:DS2_INVENTORY_OUT
~~~

Repeat with the Scholar database, a new output path and the Scholar target and image. The audit applies the primary-section filter, manual corrections and interior-entry review rule, then requires exact equality with every committed inventory row. Fresh exports from the retained analysis databases reproduced the original exports byte for byte. Different analysis options, signatures or prior edits can change IDA results. Investigate discrepancies without replacing the pinned inventories.

## What qualifies for credit

Only `exact` earns credit. The manifest binds a C++ symbol to one RVA. A virtual binding also needs a verified table owner and slot. The matcher checks the complete independently compiled COFF function section, with the same length and every byte equal to the file-backed span. Unresolved relocations block credit. Reports contain metadata and no original instruction bytes.

| Result | Interpretation |
|---|---|
| `different` | Equal length, different bytes. The report gives the first offset and differing position count. |
| `length` | Different extent. The first difference may be the end of the shorter section. |
| `relocations` | At least one reference still needs a verified target. |
| `review` | Conflicting boundary. Retain the evidence and withhold credit. |
| `invalid` | A rejected inventory start retained for provenance. |
| Unassigned | No implementation has been compared at the address. |

A partial reconstruction can explain some operations. A proposed semantic equivalent needs evidence for the same behavior and may still differ at the instruction level. [Compiler comparisons](COMPILER.md) document register and scheduling differences separately. Neither interpretation changes match status. The percentages on the site use exact functions divided by candidates and exact bytes divided by summed candidate lengths within one edition.
