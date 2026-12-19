# PlayStation 3 Network Test

The Network Test is an independent pre-release comparison. The [build record](../build/network-test.json)
pins one observed copy by file sizes and SHA-256 digests. Its title metadata identifies
`NPJB90625`, application and package version `01.00`, with system version field `04.4000`.
The title identifies the Network Test. These fields do not establish the test weekend,
source revision or relationship to a particular retail executable.

The 28,026,752-byte `EBOOT.BIN` has an SCE wrapper. Its clear ELF identification
fields declare ELF64, big endian, machine 21 (PowerPC64). We have no independently
reviewed function inventory for this build. The archive counts below measure resources
only. They never enter either Windows code total.

## Reproduce the measurements

Use a private, unmodified research copy outside the checkout. Point `DS2_NETWORK_TEST`
to a directory containing `PARAM.SFO` and the four recorded files under `USRDIR`.
The [verifier](../tools/network_test.py) hashes all five files before parsing. It reads
the executable header, checks the two archive directories and inspects selected
resource records in memory. It does not launch the game, interpret a protected
payload, write assets or emit game text.

```powershell
python -B tools/network_test.py --root "$env:DS2_NETWORK_TEST"
python -B tools/network_test.py --root "$env:DS2_NETWORK_TEST" --original "$env:DS2_ORIGINAL" --scholar "$env:DS2_SCHOLAR"
python -B -m unittest discover -s tests -p test_network_test.py
```

The first command must reproduce the complete JSON record. The second additionally
checks each Windows image against its own manifest. Either PC option works alone.
The last command needs synthetic data only. Another Network Test revision requires
its own reviewed fingerprints and measurements. Keep original files private.

## Count the directory before counting the resources

| Scope | Directory entries | Distinct paths |
|---|---:|---:|
| GameData | 3,706 | 3,442 |
| Menu | 1,062 | 799 |
| ESD scripts | 634 | 633 |

All 221 repeated paths in `GameData.bhd` point to identical contents at their respective
offsets in `GameData.bdt`. There are 264 excess entries. One comes from the repeated
talk script for map 10-23 and 263 come from menus. Paths are case-sensitive after
normalizing directory separators. Different paths can still share contents.

The separate regulation archive has 231 members, including 14 rows in
`UnitTestParam`. This is evidence of development data in the package. Whether any
runtime path consumes it remains open.

## A fifth layout position and only four PC literal pairs

The Network Test's `l03_01_Bonfire.flo` contains 434 records in the table under
study. For each of two five-ID ranges, read the first transform and sort by its
X coordinate. Pairing by rank gives the following comparison. The text IDs record
the nearby PC constants in instruction order.

| Position | Layout IDs | PC text ID | Original RVAs of the two layout instructions | Scholar RVAs |
|---:|---|---:|---|---|
| 1 | 3010006 / 3010020 | 10100 | 0x142822 / 0x142818 | 0xd1a5a / 0xd1a21 |
| 2 | 3010005 / 3010019 | Unassigned | Absent | Absent |
| 3 | 3010004 / 3010018 | 10102 | 0x1428c5 / 0x1428bb | 0xd1b9b / 0xd1b61 |
| 4 | 3010003 / 3010017 | 10103 | 0x142963 / 0x142959 | 0xd1cd4 / 0xd1ca3 |
| 5 | 3010002 / 3010016 | 10104 | 0x1429f8 / 0x1429ee | 0xd1e6a / 0xd1e30 |

The verifier checks RTTI and zero-based slot 41 of `FeGroupTestBonfireTop`.
The Original table at RVA `0xd54ecc` leads to `0x142780`. The Scholar table at
`0x10ba4b8` leads to `0xd1900`. All eight present layout IDs occur exactly once as
little-endian 32-bit literals in each entire PC image, inside the indicated method.
Neither ID in position 2 occurs in either file in that encoding. Text ID 10101
is absent from these methods but present elsewhere. Its gap makes an attunement
row plausible. Computed IDs, runtime availability and PS3 button behavior remain
unverified.

### What the text identifiers support

Check the archive member named `bofire.fmg` (that spelling) under both
`menu/Text/English` and `menu/Text/Japanese`. In each table, label 10101
concerns attuning spells and help ID 19001 concerns choosing a spell.
The two PC methods above contain the label/help sequences 10100/19004,
10102/19000, 10103/19002 and 10104/19003. Neither contains 10101 or
19001. The two missing IDs and two languages support an attunement
hypothesis for position 2. They do not prove a direct link between the
text and those layout records. Use the table name along with the number.
The NPC menu independently uses ID 10101. In the two Network Test bonfire
tables, labels 10102 through 10104 each contain only an ideographic space,
so a present string can still be visually blank.

## A positive control for the Smithboxes

The [PC menu checks](static-analysis.md#two-menu-flags-and-the-smithbox-route)
use item IDs 50640000 and 50650000. The Network Test has both. Of 1,254
`ItemParam` rows, 26 have identical contents after the first four bytes of
the 88-byte row. Within this group, only **50970000** has both a nonempty
English `ItemName` entry and a direct hit in the acquisition scan. It appears at
`ItemLotParam` row 110235820, offset `+0x10`. Across 306 lot rows, that offset
contains an existing nonzero item ID 240 times.

The scan looks for each group's big-endian 32-bit IDs anywhere in `ShopLineupParam`,
`ItemLotParam`, `ItemLotWeightParam` and `ItemLotTicketParam`. Neither Smithbox
appears in those tables or has a nonempty English name entry. The control confirms
the scan can detect a structurally similar item. Indirect awards, script logic
and actual availability remain unresolved.

Both Smithbox rows carry 9000 at `+0x3c` and 2700 at `+0x40`. Every item row
resolves the former field to an `ItemTypeParam` key and the latter to an
`ItemUsageParam` key. Type 9000 has byte 1 at `+0x18`, consistent with the PC
coffer hypothesis. A tempting direct field mapping fails a useful check.
The PC selector compares a runtime record at `+0x40` with 3000 (Original
`0x1f37f7`, Scholar `0x1b770b`). On the PS3 disk, 20 item rows carry 3000
at `+0x3c` and none at `+0x40`. The runtime resolver below explains why a direct field overlay is unreliable.

### Following the item keys on Windows

The Windows resolvers give independent evidence for the changed field
offsets. The table follows the three parameter filenames from registration to
the result caches. Each pair gives Original and Scholar RVAs or field offsets.

| Table | Filename reference | Handle accessor | Resolver input | Result pointer |
|---|---|---|---|---|
| ItemParam | 0x1f668c / 0x1ba857 | 0x1f6180 / 0x1ba720 | +0 / +0 | +0x1c / +0x38 |
| ItemTypeParam | 0x1f66d6 / 0x1ba8a7 | 0x1f61a0 / 0x1ba740 | +4 / +8 | +0x20 / +0x40 |
| ItemUsageParam | 0x1f6707 / 0x1ba8df | 0x1f61c0 / 0x1ba760 | +8 / +0x10 | +0x24 / +0x48 |

At `0x1f6940` and `0x1bae50`, the three accessors supply consecutive
resolver inputs. Original reads the item row at `+0x40` and `+0x44`
at `0x1f6e80` and `0x1f6e8c`. Helpers `0x1f6bd0` and `0x1f6c30`
resolve the type and usage respectively. Scholar reads the same fields
at `0x1bb147` and `0x1bb16a` and uses `0x3e8f0` for both lookups.
The first result supplies the category byte at `+0x18`. This places the
two PC runtime keys four bytes later than their apparent counterparts
in the Network Test disk rows. The reason for the shift and the actual
values in the PC editions remain open.
