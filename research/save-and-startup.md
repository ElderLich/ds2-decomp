# Save records and startup fields

These are static observations from the two [reference images](../build/targets.json). Addresses are RVAs, offsets are relative to the object in question and slot numbers start at zero. No game process or player save is needed.

## Thirteen shared record values

In each edition, the RTTI name starts with `SaveData` followed by the suffix in the first column. The virtual method at slot 1 returns the same integer in both images for every pair. Ten also use that number as a length in the neighboring operations. The exact interpretation of the other three values remains tentative.

| Class suffix | Original RVA | Scholar RVA | Return value | Length also observed in slots |
|---|---:|---:|---:|---|
| Player | 0x2b34a0 | 0x2e5cc0 | 860 | 2, 3 |
| Game | 0x2b23e0 | 0x2e4700 | 1,136 | 2, 3 |
| Option | 0x2b3410 | 0x2e5c20 | 812 | — |
| LoadInfo | 0x2b2ed0 | 0x2e5560 | 4,976 | — |
| ShopLineup | 0x2b23f0 | 0x2e4750 | 4,004 | 2 |
| Network | 0x2b2f70 | 0x2e5700 | 1,564 | 2, 3 |
| Obj | 0x2b30f0 | 0x2e5880 | 203,120 | — |
| Enemy | 0x2b2400 | 0x2e46e0 | 39,984 | 2, 3 |
| Generator | 0x2b2410 | 0x2e4710 | 118,944 | 2, 3 |
| Event | 0x2b2420 | 0x2e46f0 | 8,648 | 2, 3 |
| ItemInventory2 | 0x2b2430 | 0x2e4730 | 65,724 | 2 |
| ItemPack | 0x2b2470 | 0x2e4740 | 5,012 | 2, 3 |
| GetObjItem | 0x2b2480 | 0x2e4720 | 1,540 | 2, 3 |

For a reproducible example, follow the Player tables at `0xd64460` and `0x10da260`. Their slot 2 methods at `0x2b34b0` and `0x2e5dc0` use 860 as a buffer length. Slot 3 at `0x2b3550` and `0x2e5cd0` also uses 860. Matching these values cannot establish the binary layout of each field or save compatibility between editions.

The Scholar table at `0x10da300` belongs to `SaveDataLoadInfo2`. It shares its slot 1 target with `SaveDataLoadInfo` at `0x10da2d8`. Slots 2 and 3 go to distinct implementations in each table. The two names receive **one** six-byte credit at `0x2e5560`.

The original inventory included all 13 leaves. Scholar identified only Option, LoadInfo, Network and Obj. Each of the remaining nine Scholar targets is a relocated virtual pointer at a gap in the IDA index. Each reads as an immediate return value followed by a return instruction, with no branches, unwind overlap or intervening entry. Each independent C++ section matches that six-byte extent. Recheck using [the inventory audit](../SCOPE.md) and [save.cpp](../src/save.cpp).

## Field roles across the application tables

The `KatanaMainApp` tables are at `0xd64e84` and `0x10db028`. The two constructors at `0x2b7af0` and `0x2ec180` initialize the fields below. The application setup routines at `0x2b8490` and `0x2eed00` write the value 2 and install a service pointer. Shutdown at `0x2b8300` and `0x2ef290` uses that pointer and clears it. Its concrete type remains unknown.

| Observation | Original | Scholar |
|---|---|---|
| Slot 2 pointer field | +0x194 | +0x358 |
| Startup value field | +0x1a0, slot 7 | +0x378, slot 8 |
| Options operation | Slot 12 sets +0x44 to 29 | Slot 15 sets +0x4c to 31 |
| Event object pointer | +0x88 | +0xd0 |

The paired options operations both return true. Their field names and the meaning of 29 and 31 remain open. The last row belongs to a separate `EventEzStateObjCtrl` table at `0xd744fc` / `0x10efda8`. Slot 16 at `0x3f91f0` / `0x472b50` calls slot 18 and passes the result on. Slot 15 also uses the field as an object pointer.

Scholar's options writer at `0x2efa90` and event getter at `0x4739e0` are supplemental leaves. Each has a relocated, owner-checked virtual slot, a straight-line operation and a return. They occupy ten and eight bytes respectively, with no intersection with another IDA entry or a declared unwind range. Compare [application.cpp](../src/application.cpp) with the two per-edition reports.
