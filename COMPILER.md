# Toolchain evidence and compiler experiments

The [verified reports](build/verified.json) use **Visual Studio 2010 SP1 x86** (file version 16.0.40219.1) for the original and **Visual Studio 2012 Update 4 x64** (17.0.61030.0) for Scholar. Both historical compilers reproduce full sections that a modern toolset missed. The PE files have mixed contributions. These results establish effective recipes for the reviewed functions. They cannot establish a single compiler or setting for every original object. See [local compiler setup](TOOLCHAINS.md).

## Reproduce the evidence

Follow the setup guide for `DS2_CL_X86` and `DS2_CL_X64`, then set `DS2_ORIGINAL` and `DS2_SCHOLAR` to the paths of your private research copies. From the repository root, run these checks with Python 3.10 or later. The first pair needs only the reference files. The second pair also needs trusted MSVC build tools. Use `--cl` to select a compiler explicitly for a probe.

~~~powershell
python -B tools/provenance.py original --image $env:DS2_ORIGINAL
python -B tools/provenance.py scholar --image $env:DS2_SCHOLAR --around 0x140450
python -B tools/probe.py original --image $env:DS2_ORIGINAL
python -B tools/probe.py scholar --image $env:DS2_SCHOLAR
~~~

Both scripts use the [pinned image fingerprints](build/targets.json). Neither runs the game or modifies the ledger. Only [the normal comparison and review process](CONTRIBUTING.md) can establish a new match.

## Evidence inside the images

The PE linker fields alone give major and minor versions. The Rich header also records contributing tool IDs, build numbers and counts. Both headers passed the linker checksum test. The interpretations below use the [richprint build table](https://raw.githubusercontent.com/dishather/richprint/master/comp_id.txt). Counts describe contributions and cannot establish how many functions a tool produced.

| Target | PE linker | Dominant C++ ID | Count | Linker ID | Likely toolset |
|---|---|---|---:|---|---|
| Original | 10.0 | `0xAB` build 40219 | 4,432 | `0x9D` build 40219 | VS 2010 SP1 |
| Scholar | 11.0 | `0xCF` build 61030 | 4,646 | `0xCC` build 61030 | VS 2012 Update 4 |

The original also has a C++ contribution from build 30319. Scholar has 92 contributions under C++ ID `0xCF` build 50929 and 73 under the same ID with build 61232. Headers alone cannot identify which objects supplied the menu code, distinguish middleware from game code or establish the original release date.

After moving spans with interior virtual entries into boundary review, 60,664 of 60,813 original candidate starts and 79,933 of 89,779 Scholar candidate starts were 16-byte aligned. Alignment helps prioritize boundary review. It cannot validate an entry on its own.

All five held x86 spans combine one or two secondary-base adjustor thunks with a probable deleting destructor. The object offsets in each RTTI complete object locator agree with the adjustments. For example, `MapObjStateActComponent` has secondary entries at `0x20CB20` and `0x20CB30` for offsets `+0x1C` and `+0x18`. Both transfer to the primary entry at `0x20CB40`. Counting this as one contiguous game function would include compiler-generated control transfers and alignment gaps. The other four involve `MapObjStatueComponent`, `DLWin32DialogAssertHandler`, `IMOSoundManager` and `hkpCollisionCallbackUtil`. Reproduce the six interior targets with `python -B tools/audit.py original --image $env:DS2_ORIGINAL --examples 6`.

Scholar has 95,434 ordered [x64 unwind ranges](https://learn.microsoft.com/en-us/cpp/build/exception-handling-x64). Of these, 32,447 have chained info, 49,201 have neither handler flag, 14 have just the exception-handler flag, 4,658 have just the termination-handler flag and 9,114 have both. Splits and leaves prevent a one-to-one mapping to functions. Around the corrected action slot, three adjacent ranges cover `[0x140350, 0x140446)`. The next begins at `0x140470`. Neither disputed start lies in these ranges. The five-byte leaf at `0x140450` has independent virtual-slot evidence. See [boundary changes](build/boundaries.json).

## Historical compiler controls

The matched profile for each build uses `/nologo /c /O2 /Gy /GS- /Zl /GR- /Oy-`. VC10 warns D9002 and ignores `/arch:IA32`. The current recipe omits it for VC10 and rejects D9002 during comparison. The portable setup leaves the system toolchain unchanged.

- [Original transition](https://github.com/ElderLich/ds2-decomp/commit/2714d87) retained every earlier match. The same six C++ files went from 36 matches and 248 bytes to 44 and 459. The two list lookups, transition grid, three choice setters, nested player query and animation lookup account for all 211 new bytes.
- [Scholar transition](https://github.com/ElderLich/ds2-decomp/commit/5d26f7a) gained 27 bytes at `actionMask` and `nestedValue`. A first unchanged-source run also lost both level-up selectors. On x64, testing the masks directly recovered both. On x86, converting to Boolean first retained the original shift-and-test instruction sequence. The already verified x86 selectors stayed exact.
- In the [next eight menu methods](https://github.com/ElderLich/ds2-decomp/commit/361c028), modern x64 MSVC produced the right length for every function but differed in every body. VC11 reproduced all 753 bytes. This independent control strengthens the case for the historical toolchain.

These counts describe the samples at the linked transitions. Run the probe again to measure a larger current checkout.

| Single change | VC10 x86 out of 44 | VC11 x64 out of 46 |
|---|---:|---:|
| Baseline | 44 | 45 |
| Replace `/O2` with `/O1` or add `/Os` | 33 | 41 |
| Replace `/O2` with `/Ox` | 44 | 45 |
| Test `/GR`, `/GS`, `/Ob0` and `/EHsc` separately | 44 | 45 |
| Set `/Oy` on x86 or remove `/Oy-` on x64 | 34 | 45 |
| Add `/arch:SSE2` | 44 | — |

The x86 sample distinguishes frame-pointer omission and size optimization. Ties cannot identify the original RTTI, exception, inlining or instruction-set settings. Scholar's floating-point relocation remains uncredited in every trial.

## Earlier modern compiler controls

These measurements used MSVC 19.52.37032.0 from the 14.52.37025 tools directory at [the 44-function checkpoint](https://github.com/ElderLich/ds2-decomp/commit/37f9323).

The probe starts with the [matcher's recipe](tools/match.py). Each subsequent trial changes one option and compares the new COFF functions against the same image. The reported deltas are relative to accepted RVAs in the manifest. Each trial discards its objects. The [verification record](build/verified.json) includes the driver, front-end and back-end fingerprints for the official builds.

| Change to the recipe | Original exact results out of 44 | Scholar exact results out of 44 |
|---|---:|---:|
| Baseline `/O2 /Gy /GS- /Zl /GR- /Oy-`, plus `/arch:IA32` on x86 | 36 | 41 |
| Replace `/O2` with `/O1`, or separately add `/Os` | 34 | 41 |
| Replace `/O2` with `/Ox` | 36 | 41 |
| Test `/GR`, `/GS`, `/Ob0` and `/EHsc` separately | 36 | 41 |
| Replace `/Oy-` with `/Oy` on x86, remove `/Oy-` on x64 | 33 | 41 |
| Replace `/arch:IA32` with `/arch:SSE2` on x86 | 35 | — |

The size-oriented x86 trials lose `actionMask` and the top list's constant extent. Frame-pointer omission loses `actionMask`, `clearFlag` and `MainApp::configure`. The [x86 SSE2 option](https://learn.microsoft.com/en-us/cpp/build/reference/arch-x86) loses `actionMask`. Nearby x86 menu builders nevertheless use vector registers. A single uniform historical target architecture switch remains unproven. Microsoft documents [frame-pointer omission](https://learn.microsoft.com/en-us/cpp/build/reference/oy-frame-pointer-omission) as an x86 option.

No alternate trial closed a new row. These small functions give little leverage over inlining, exception handling or stack-cookie settings. The original images retain class RTTI, and the matcher now checks the owner at each bound table. The `/GR-` flag applies to our partial C++ models. It says nothing about the original game's global RTTI setting.

## Why the modern compiler differed

All addresses here are RVAs. The x86 methods fit [MSVC thiscall](https://learn.microsoft.com/en-us/cpp/cpp/thiscall) with the object in ECX and callee stack cleanup. The [x64 ABI](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention) puts the object in RCX and the next two integer arguments in RDX and R8. Unused argument types and the exact source declarations remain tentative.

- **Sub-action flags.** The old single 16-bit field produced a register clear followed by a register store. Two adjacent byte fields explain the separate x86 reads at `0x198480` and `0x1984A0`, the writes at `0x25A1F0` and `0x198490`, and the corresponding x64 writes at `0x140340` and `0x140330`. Assigning false to both fields produces the reference's immediate store on both targets, seven bytes each. The observed setters and callers support Boolean use. Other classes can share the same short bodies.
- **Menu coordinates.** In slots 35–37 the top group uses the first argument with extents `(count, 1)`. Icon help uses the second with `(1, count)`. The transition list checks both bounds before indexing a pointer table of 24-byte rows. Scholar reproduces all three lookups. With modern MSVC the x86 top and icon lookups each differ in seven positions beginning at offset 11. The reference loads the row base before scaling the index, while modern MSVC keeps a separate scaled temporary. The x86 grid lookup saves an extra register and grows from 41 to 44 bytes. Negative indices remain outside the modeled caller contract.
- **Choice builder.** Append paths `0xD3890` and `0xD3F70` pass the subobject at `+0x2C` to `0xD2DE0`. It increments the count at subobject offset `+0x400`, checks capacity 256 and writes the last slot. Thus the builder's count at `+0x42C` selects `slots[count - 1]`. The effective displacement `+0x28` had suggested 257 slots. The builder at `0x1461B0` chains the setter results as the next receiver. The reference moves the receiver into EAX early. Modern MSVC does so after the writes. The two 25-byte flag setters differ in 17 positions each. The 31-byte pair setter also schedules its first argument earlier and differs in 23 positions.
- **Scholar action mask.** At `0x13EED0` the reference conditionally selects 8 for action 13. Modern MSVC materializes a Boolean and shifts it three places. The first disagreement is at offset 6, with 13 bytes generated against 15 expected.
- **Shared constants.** Kindle slots 6 and 7 supply constant Boolean results. Slot 2 returns 1.0 in both editions. The x86 floating-point constant is self-contained. Scholar's nine-byte body references a literal through a COFF relocation. The tool correctly withholds credit until the literal can be independently bound and verified.
- **Further controls.** The nested AI player query uses an intermediate ECX or RCX in the reference. Modern code reuses EAX or RAX. Only two positions differ in each edition. The x86 animation lookup has the same scheduling issue as the menu rows with a 20-byte stride. Both original methods now match with VC10. VC11 reproduces the Scholar nested query.
