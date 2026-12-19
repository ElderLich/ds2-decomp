# Static analysis of the two PC images

All code and table addresses here are **RVAs** in the [pinned images](../build/targets.json). Add `0x400000` for the original or `0x140000000` for Scholar to get virtual addresses. Slots start at zero. The research used IDA 9.2 and Hex-Rays on private database copies, then checked table entries, control flow and operands directly against file-backed PE sections. No game was run. The March archive's retail status remains open.

The [subsystem inventory](../build/subsystems.json) gives starting points for investigation. A **high** confidence association has a checked virtual slot, an instruction referencing an RTTI-identified table or a direct link from a traced dispatcher. **Medium** marks inferred owners and helper roles. A row identifies one research context for an address, including inherited methods and code shared by unrelated classes. The same address can serve several subsystems. This sample measures neither subsystem size nor matching progress. Only [compiled comparisons](../build/verified.json) establish byte credit.

## Why the Scholar entry starts at 0x140450

The old IDA record proposed a 14-byte function at `0x140447`. Its second instruction begins at `0x14044c` and consumes the first byte of a separately referenced function. The earlier decoding writes two nonvolatile registers without preserving them and performs an operation through an uninitialized register. IDA found no incoming references to the proposed start. A direct near-call and near-jump search over the primary code section also found none. The preceding function returns at `0x140444` and a breakpoint separates it from this record.

Seven distinct RTTI tables instead agree on the **same slot 5 target**. In the original it is `0x198460`. In Scholar it is `0x140450`, or VA `0x140140450`. Starting at the latter gives a five-byte leaf that clears the byte at offset `0x20` of the first explicit argument and returns at `0x140454`. The control flow, destination argument and field agree with x86. Each row below names an owner by inserting the first column into `ChrEvent…ActionCtrl`.

| Owner fragment | Original table | Scholar table | Scholar slot 5 address |
|---|---:|---:|---:|
| KickGimmick | 0xd576fc | 0x10bf578 | 0x10bf5a0 |
| KindleBonfire | 0xd57754 | 0x10bf628 | 0x10bf650 |
| LevelUp | 0xd57804 | 0x10bf788 | 0x10bf7b0 |
| LightTorch | 0xd5785c | 0x10bf838 | 0x10bf860 |
| PickUpItem | 0xd578bc | 0x10bf8f8 | 0x10bf920 |
| Sub | 0xd57914 | 0x10bf9a8 | 0x10bf9d0 |
| WhiteDoor | 0xd5796c | 0x10bfa58 | 0x10bfa80 |

The PE exception directory begins at `0x189a000` and contains 95,434 12-byte records. The surrounding `.pdata` section contains additional data. Use the directory's declared size. The chained ranges `[0x140350, 0x140368)`, `[0x140368, 0x140407)` and `[0x140407, 0x140446)` share a root at `0x140350`. The next range starts at `0x140470`. This rules out overlap with those unwind records. Leaf functions can lack unwind records, so the gap by itself cannot establish a boundary.

The [boundary record](../build/boundaries.json) preserves the invalid IDA span and adds the reviewed five-byte entry once. As a follow-up, inspect `ChrEventSubActionCtrl` slot 4 at `0x140460` against original `0x198440`. Its pointer also lands inside an earlier decode. It needs its own review.

### Repeat the table and exception-directory checks

From the repository root with `DS2_ORIGINAL` and `DS2_SCHOLAR` pointing to private research copies, run the following in a Python interpreter with assertions enabled. It uses the project image reader, including full file fingerprint and RTTI checks. Confirm the instruction boundaries separately in a disassembler.

~~~python
import os
import struct
import sys
sys.path.insert(0, "tools")
from match import Image, manifest

owners = {
    "KickGimmick": (0xd576fc, 0x10bf578),
    "KindleBonfire": (0xd57754, 0x10bf628),
    "LevelUp": (0xd57804, 0x10bf788),
    "LightTorch": (0xd5785c, 0x10bf838),
    "PickUpItem": (0xd578bc, 0x10bf8f8),
    "Sub": (0xd57914, 0x10bf9a8),
    "WhiteDoor": (0xd5796c, 0x10bfa58),
}
for col, (build, start) in enumerate([("original", 0x198460), ("scholar", 0x140450)]):
    image = Image(os.environ["DS2_" + build.upper()], manifest(build)[0])
    for key, tables in owners.items():
        name = "ChrEvent" + key + "ActionCtrl"
        image.check_slot(dict(vt=hex(tables[col]), slot=5, owner=name, rva=hex(start)))
    print(build, "seven verified slot bindings")

pe = struct.unpack_from("<I", image.b, 60)[0]
directory, size = struct.unpack_from("<II", image.b, pe + 24 + 112 + 3 * 8)
assert (directory, size) == (0x189a000, 95434 * 12)
rows = list(struct.iter_unpack("<III", image.at(directory, size)))
assert [(a, b) for a, b, _ in rows if a < 0x140470 and b > 0x140446] == []
for a, b, unwind in rows:
    if 0x140350 <= a <= 0x140470:
        print(hex(a), hex(b), hex(unwind))
~~~

## Controller structure and dispatch

RTTI names `ChrEventSubActionCtrl` as a base at offset zero. The Kindle constructor at `0x1978b0` / `0x13ee60` calls the base constructor at `0x198410` / `0x13fb80`, then installs the derived table. Slot 0 at `0x197960` / `0x13ee90` follows a deleting destructor pattern. It calls base teardown, tests bit 0 of a flags argument and conditionally releases storage.

| Observation | Original | Scholar |
|---|---:|---:|
| State bytes following dispatch pointer | +0x04, +0x05 | +0x08, +0x09 |
| Reset both bytes, slot 8 | 0x198470 | 0x140320 |
| Set first byte via Kindle slot 10 | 0x197934 → 0x25a1f0 | 0x13ef27 → 0x140340 |
| Set second byte via Door slot 9 | 0x1970be → 0x198490 | 0x13e80e → 0x140330 |
| Set second byte via Gimmick slot 9 | 0x197c47 → 0x198490 | 0x13f12a → 0x140330 |

The x86 Door slot 10 checks the second byte through `0x1984a0` at `0x1970d6` and the first through `0x198480` at `0x1970e9`. This explains why the single two-byte reset is compatible with two Boolean fields. The individual gameplay meanings remain unknown. Slots 2, 6 and 7 also have shared constant bodies.

The action selector at `0x2e9210` / `0x329c20` sends action 13 through the Kindle controller. Slot 1 tests 13 and returns mask 8 on equality. Action 14 instead takes the no-controller branch and reaches the ordinary bonfire interface via the direct dispatcher call at `0x2ea39c` / `0x32a34b`. Both paths reference the bonfire component. The action numbers do not select individual map locations.

## The menu uses two axes

The earlier `rowAt` prototype left one argument unexplained. Three related tables resolve it. Slots 33 and 34 read the context pointer and count at `+0x28/+0x2c` in the original and `+0x38/+0x40` in Scholar. Slot 35 accepts two integer coordinates. The table shows the corresponding dimensions reported by slots 36 and 37.

| Type after FeGroupTestBonfire | Original table | Scholar table | Slot 35 indexes | Slot 36 | Slot 37 |
|---|---:|---:|---|---|---|
| Top | 0xd54ecc | 0x10ba4b8 | First argument | Count | 1 |
| LevelUpIconHelp | 0xd54ac4 | 0x10b9c28 | Second argument | 1 | Count |
| LevelUp | 0xd54ba4 | 0x10b9d78 | Second argument | 1 | Count |
| TransitionList | 0xd54fd4 | 0x10ba868 | Both arguments | First extent | Second extent |

The evidence agrees with the RTTI bases `FeGroupListLR`, `FeGroupListUD` and `FeGroupGrid`. Each list uses a 24-byte element stride. The grid indexes an array of pointers at `+0x38` / `+0x50` with the first argument and then a 24-byte element with the second. Its two limits are at `+0x30/+0x34` or `+0x44/+0x48`. All three slot 35 implementations make signed upper-bound checks. A negative coordinate can pass these checks. How callers constrain it needs separate evidence.

The warehouse also has multiple interfaces. RTTI places `FeInventoryJobFactory` at `+0xec` / `+0xf8` and `FeGroupFactory` at `+0xf0` / `+0x100`. The latter's slot 1 at `0x144de0` / `0xd73b0` invokes the mode selector at `0x144cf0` / `0xd87c0`. The primary warehouse table alone misses that path.

## Two menu flags and the Smithbox route

The x86 builder's array starts at `+0x2c` and holds 256 pointers. The count at `+0x42c` selects the last row after append. The apparent base `+0x28` in the setters includes the subtraction of one pointer. The independent dialog consumer sees the array at `+0x24` and count at `+0x424` relative to the embedded list. The corresponding Scholar list has an aligned array at `+0x28` and count at `+0x830`.

| Evidence | Original | Scholar |
|---|---:|---:|
| Opening menu builder | 0x1466d0 | 0xd6dc0 |
| Weapon and armor lookup calls | 0x146722, 0x146739 | 0xd6e1c, 0xd6e29 |
| Keep flag setter | 0xd3250 | 0x2c680 |
| Filtering helper | 0xd4200 | 0x2b670 |
| Secondary flag setter | 0xd3270 | 0x2baf0 |
| FexCommandSelectDialog primary table | 0xd4eb8c | 0x10ae118 |
| Dialog row helper | 0xc9900 | 0x1d180 |

The **keep flag** at row `+0x70` / `+0xa0` controls compaction. A zero value removes a pointer from a working copy and shifts later entries down. The **adjacent flag** at `+0x71` / `+0xa1` has an observable second role. In both editions `FrontendEx::FexCommandSelectDialog` slots 1, 25 and 40 reach the same row helper. The helper fetches the flag at `0xc9b0d` / `0x1d405`, chooses an argument for a virtual call and, if another object exists, writes a state to its `+4` / `+8` field.

| Adjacent flag | Argument at 0xc9b66 / 0x1d44e | State at 0xc9b84 / 0x1d467 |
|---|---:|---:|
| Zero | 122 | 2 |
| Nonzero | 112 | 3 |

The exact effect on appearance and input remains open. A separate pair of row fields at `+0x48` / `+0x68` goes to `0xc80d0` / `0x1cc70` immediately before this flag lookup. The helper tests the second word of that pair for zero. The primary evidence connects the setter, storage and consumer without assigning a visual meaning to either number.

The original checks IDs 50640000 and 50650000 and applies their nonzero results to rows 10105 and 10106. The calls to the retention setter are at `0x146a07` and `0x146a15`. Their callbacks at `0x1451b0` and `0x1451f0` request modes 1 and 2. Mode 3 at `0x145230` is the Item box control. Scholar retains the two item lookups but discards the results and omits the two rows from that opening builder. Both mode selectors still reach separate wrappers for 10105 and 10106 and converge on `FeGroupNpcMenuReinforce` at `0x12b4b0` / `0xaacc0`. These paths leave acquisition, localized labels, runtime access and transaction success unresolved.

### What the Smithbox lookups actually count

The two wrappers pass a mask of 3. Both dispatchers reject nonpositive IDs, inspect the resolved type's category byte at `+0x18`, take a coffer path for category 1, return zero for category 11 and otherwise call a bag helper. In the **category 1 branch**, the low two bits both being set selects a linked-list tally. This is a conditional interpretation of the program. It does not establish which records a particular installation would resolve.

| Landmark | Original | Scholar |
|---|---:|---:|
| Mask 3 wrapper | 0x1ea1e0 | 0x1abee0 |
| Category dispatcher | 0x1e5880 | 0x1a6ac0 |
| ItemInventory2CofferList table | 0xd59e4c | 0x10c4528 |
| Coffer result wrapper | 0x1f3bf0 | 0x1b7670 |
| Mask and list selector | 0x1f37b0 | 0x1b76a0 |
| List pointer if the field at record +0x40 is 3000 | +0x204c | +0x2898 |
| Other list pointer | +0x2048 | +0x2890 |
| Linked-list tally | 0x1eb900 via 0x1ebe40 | 0x1ad400 |

The traversal compares each node's ID at `+0x0c` / `+0x14` and follows its next pointer at `+4` / `+8`. For matching IDs, node tags 6, 8 and 10 at `+0x16` / `+0x1e` contribute the unsigned 16-bit quantity at `+0x18` / `+0x20`. Other tags contribute one. The original uses three comparisons. Scholar subtracts six, tests the low byte against mask `0xf9` and excludes tag 12. Both also increment a separate matching-node count. The coffer result wrapper returns the quantity sum. This leaves the gameplay labels for the two lists and the meaning of individual mask bits open.

## What survives of the debug manager

A named debug manager participates in the same static initialization sequence that leads to the game manager. It prepares shader resources. The following checkpoints distinguish that evidence from speculation about a developer menu.

| Step | Original | Scholar |
|---|---:|---:|
| KatanaMainApp table | 0xd64e84 | 0x10db028 |
| Call debug factory | 0x90abac, slot 26 | 0xaeecbb, slot 31 |
| Factory and allocation size | 0x2b7f90, 0x90 bytes | 0x2ec260, 0x118 bytes |
| AppDebugManager construction | 0xba9d0 | 0x9e50 |
| Store on application | +0x40 | +0x68 |
| Call manager slot 2 | 0x90abb8 | 0xaeeccb |
| AppDebugManager slot 2 | 0xba9f0 | 0x9ed0 |
| DebugManager base slot 2 | 0x9129a0 | 0xaf48f0 |
| Shader helper | 0x953c60 | 0xb4f820 |
| Later app setup call | 0x90abe1, slot 18 | 0xaeecfe, slot 21 |
| ModelTestScene constructor call | 0x2b8657 | 0x2eef41 |
| GameManagerImp constructor | 0x1f9a30 | 0x1c03c0 |

The base method passes an embedded object at `+4` / `+8` to the helper. Look for its references to the shader directory and `.fxo` suffix. The original selects a `Simple` subdirectory and Scholar selects `Simple_SM5`. The later `ModelTestScene` setup reaches `GameManagerImp`. Similarly, `FeSceneTestBonfire` is constructed in the action 14 path. A test name alone cannot establish developer access, a separate viewer or an unused feature.

## Level-up and spell selection menus

The [test menu views](../src/test_menus.cpp) separate a dispatch subobject from its embedded child. In `FeGroupTestBonfireLevelUp`, slot 19 at `0x13bfd0` / `0xcd8d0` adds either 2 or 3 to the parent value, writes the result in the child, invokes child slot 8 and submits the child through dispatcher slot 0. The child starts at `+0x70` / `+0xd0`. Original slot 1 at `0x13bd70` saves a pointer-sized argument and sets mode 1.

The secondary table is at `0xd54b7c` / `0x10b9ec8`. Its complete object locator places the dispatcher at `+0x34` / `+0x50`. Slot 7 at `0x13ed10` / `0xc8220` checks whether the child's byte at `+0x12` / `+0x1e` is clear. The Scholar constructor at `0xc7a80` references the two tables at `0xc7a91` and `0xc7ade`. It initializes the child at `+0xd0`. This yields the observed displacement of `0x9e` from the secondary base. The relocated pointer at `0x10b9f00` targets a 12-byte leaf ending at the return at `0xc822b`. Neither the IDA entry inventory nor the unwind directory covers it. The next distinct virtual target is at `0xc8230`. This is the basis for adding a single manual boundary.

Scholar primary slot 1 at `0xc8730` also reproduces 15 bytes in an experiment. It falls inside the held 25-byte span starting at `0xc8726`. The ten preceding bytes could lead into the same tail. We leave the span under review with no credit.

In `FeTestBonfireSpellBookItemSelectMenu`, slot 19 at `0x1400d0` / `0xd1030` submits the child only when the parent gate is nonzero and the same child byte is clear. This establishes a common dispatch condition. The names alone cannot determine whether these screens were available to players.

## Item parameter tables

The [three accessors](../src/item_tables.cpp) read handles at `+4`, `+0xc`, `+0x14` / `+8`, `+0x18`, `+0x28`. Each assumes a resource exists. It returns the embedded table at resource offset `+0x8c` / `+0xc8` only when the pointer at `+0x94` / `+0xd8` is nonzero. The three original methods are 21 bytes each and their Scholar counterparts are 24 bytes each. The order follows the parameter filename references and the three consecutive inputs to the resolver.

| Resource | Original accessor | Direct caller RVA | Scholar accessor | Direct caller RVA |
|---|---|---|---|---|
| ItemParam | 0x1f6180 | 0x1f694f | 0x1ba720 | 0x1bae68 |
| ItemTypeParam | 0x1f61a0 | 0x1f6958 | 0x1ba740 | 0x1bae73 |
| ItemUsageParam | 0x1f61c0 | 0x1f6962 | 0x1ba760 | 0x1bae7f |

Both Windows resolvers read the next two keys at item offset `+0x40` and `+0x44`. The original reads at `0x1f6e80` and `0x1f6e8c`. Scholar reads at `0x1bb147` and `0x1bb16a`. Distinguish the in-memory item from the resource handle and the embedded table.

## Shared menu group operations

The [group controller](../src/group_control.cpp) uses slot 33 to obtain an array of pointers and slot 34 to obtain its signed count. Slot 35 separately computes a row address. An entry has a state at `+4` / `+8` and a key at `+0xc` / `+0x10`. The group key is at `+0x18` / `+0x28`. These names describe the observed comparisons. The meanings of states 1 through 4 in the interface are still open.

| Slot | Original RVA | Scholar RVA | Observed operation |
|---:|---|---|---|
| 3 | 0x165bc0 | 0x106240 | Set all states to 2 |
| 4 | 0x165c00 | 0x106190 | Change 4 to 3 |
| 5 | 0x165c50 | 0x106290 | Change 2 to 3 |
| 6 | 0x165ca0 | 0x1061f0 | Set all states to 1 |
| 7 | 0x165ce0 | 0x106140 | Call slot 4, then assign 4 at an index passing an unsigned bounds check |
| 8 | 0x165d30 | 0x106bb0 | Assign 4 at every matching key, then dispatch slot 38 even if the array is absent |
| 9 | 0x165d90 | 0x106030 | Stop on the first true result from entry slot 1 |
| 23 | 0x1661e0 | 0x108160 | Dispatch entry slot 17, remembering the last key that passed entry slot 1 |

Slot 23 skips only the last successful key. A failed predicate leaves the remembered key unchanged. To check code sharing, group the output of `tools/audit.py`'s `slot_targets` by slot and target. For every row, the same set of 84 tables within each edition uses that address in that slot. `FeGroupTestBonfireTop` supplies one reproducible binding. Counting all 84 aliases would overstate progress.

## Level-up action selectors

The two [level-up methods](../src/level_up.cpp) belong to `ChrEventLevelUpActionCtrl`. The table addresses are `0xd57804` and `0x10bf788`. Both methods follow the first pointer in the second explicit argument, then a state pointer at `+0x9c` / `+0xc8`. They read a 32-bit field at state offset `+0xbc` / `+0xfc`. The unused argument and pointer type names are provisional.

| Virtual slot | Original RVA and bytes | Scholar RVA and bytes | Return value in priority order |
|---|---|---|---|
| 10 | `0x197f40` · 74 | `0x13f420` · 53 | Bit 24 gives 4, bit 25 gives 5, bit 23 gives 3, otherwise 2 |
| 13 | `0x197f90` · 61 | `0x13f4a0` · 46 | Bit 24 gives 4, bit 25 gives 5, otherwise 2 |

Bits are zero-based. Only when both higher flags are clear and bit 23 is set do these methods disagree. The short branch and the bitwise form of slot 10's fallback express the same choice. The compiler for each target reproduces its own complete span. The callers still need to establish the gameplay meaning of each code.

## Rechecking another subsystem

1. Choose an entry from the [inventory](../build/subsystems.json) and verify its edition and extent in the corresponding TSV. Confirm the file identity using [the local comparison](../README.md).
2. For a table entry, read a pointer at `table + slot × pointer size`, subtract the image base and check the target. For a table reference, inspect the instruction at the stated RVA and follow its absolute or RIP-relative operand.
3. Read the complete object locator one pointer before the table. Follow its type descriptor and class hierarchy descriptor. The original uses absolute addresses in these fields and Scholar uses image-relative offsets. Check the subobject offset before identifying a primary table.
4. For a direct call, follow the branch and inspect how the arguments and result are used. Compare the other edition independently. Keep uncertain semantics in the notes and give shared code one address in each inventory.

For example, lookup of `AiPlayerGameParamCalculator` gives a `ChrGameParamCalculator` base. Slot 8 follows two object pointers and reads a 32-bit value at offset 4 in both builds. Slot 25 follows one pointer and reads at `+0x104` / `+0x170`. Neither value has a verified gameplay name. The animation sample also includes Havok-facing code. Table membership alone cannot distinguish every engine wrapper from middleware.
