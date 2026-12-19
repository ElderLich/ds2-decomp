# Dark Souls II · Decompilation

[Function register](https://elderlich.github.io/ds2-decomp/) · [Contributing](CONTRIBUTING.md) · [Scope](SCOPE.md) · [Compiler study](COMPILER.md) · [Static evidence](research/static-analysis.md)

An independent preservation project. We write C++ for individual Windows functions and check whether a local compiler reproduces every byte at a verified address. We also study an earlier PlayStation 3 Network Test. The project produces comparison reports. It does not build a playable game.

## Three independent targets

| Target | Reference | CPU | Tracked | Exact functions | Matched bytes |
|---|---|---|---:|---:|---:|
| `original` | Windows archive dated 6 March 2014 | x86 | 61 | 61 / 60,813 | 1,373 / 10,316,342 |
| `scholar` | Scholar of the First Sin, file version 1.0.3.0 | x64 | 60 | 59 / 89,779 | 1,397 / 16,270,613 |
| `network-test-ps3` | PlayStation 3, NPJB90625, 01.00 | PowerPC64 | Data study | Unmeasured | Unmeasured |

The 32-bit build is our primary target. Its label and PE timestamp agree. Its relationship to the initial retail release is unresolved. A different executable needs a new fingerprint and its own inventory. The two totals never merge.

The denominators are provisional candidate spans and their summed lengths. They can include runtime code and misidentified fragments. We hold conflicting boundaries outside the totals. A virtual function shared by several classes counts once per address. See [image fingerprints and function assignments](build/targets.json), the [verification record](build/verified.json) and [inventory audit](SCOPE.md).

## Identify the PS3 Network Test

The [separate build record](build/network-test.json) fingerprints five files. It tracks resource paths, bonfire layout positions and Smithbox item records. There is no verified console function inventory. Read [the Network Test findings](research/network-test.md) for cross-edition checks and what the missing second position may mean.

~~~powershell
$env:DS2_NETWORK_TEST = Read-Host "Private research directory containing PARAM.SFO and USRDIR"
python -B tools/network_test.py --root $env:DS2_NETWORK_TEST
~~~

## Try a local Windows comparison

Use a Windows machine, Python 3.10 or later, the appropriate [historical C++ compiler](TOOLCHAINS.md) and your own matching reference image. The setup guide covers private compiler folders without running either installer. Keep the executable outside the repository. No third-party Python packages are needed.

~~~powershell
$env:DS2_ORIGINAL = Read-Host "Path to your original research copy"
$env:DS2_SCHOLAR = Read-Host "Path to your Scholar research copy"
$env:DS2_CL_X86 = Read-Host "Path to Visual Studio 2010 SP1 x86 cl.exe"
$env:DS2_CL_X64 = Read-Host "Path to Visual Studio 2012 Update 4 x64 cl.exe"
python -B tools/match.py original --image $env:DS2_ORIGINAL
python -B tools/match.py scholar --image $env:DS2_SCHOLAR
~~~

Run either command independently. The matcher checks the entire file's SHA-256 and architecture before compiling. The original uses x86 MSVC 16.0.40219.1 from VS 2010 SP1. Scholar uses x64 MSVC 17.0.61030.0 from VS 2012 Update 4. Use `--cl`, `DS2_CL_X86` or `DS2_CL_X64` to select a compiler. Automatic discovery via vswhere usually finds a modern compiler that misses some matches. No disassembler or IDA installation is needed for these checks.

Use `--report` with a **new** file path to keep a metadata-only report. Each run builds in a temporary directory, reads object files and checks complete function spans in the file-backed code section. The reference executable and the generated code are never run. Open rows may differ. The command exits unsuccessfully if an accepted match regresses, an assigned symbol disappears, or an input fails verification.

## Without a game image

~~~powershell
python -B -m unittest discover -s tests
python -B tools/progress.py
python -B tools/progress.py --check-history
~~~

These checks validate the target inventory, synthetic fixtures, source fingerprints and generated site. The last command needs a full Git clone to replay historical checkpoints. Only a separate local comparison with an owned image establishes a new byte match. Open `docs/index.html` directly for the same interactive register as GitHub Pages.

## How to read the tree

- `src/` contains partial C++ views with descriptive names. Unknown fields are left opaque.
- `build/*.tsv` records the relative virtual address in hexadecimal, span in decimal bytes and analysis classification. No instruction bytes are stored.
- `tools/match.py` reads PE images and Microsoft COFF objects. It refuses to award credit for an unresolved relocation.
- `tools/audit.py` checks virtual targets against the inventory and optionally reconstructs it from a private IDA export.
- `tools/provenance.py` reads compiler and unwind metadata. `tools/probe.py` explores flags without awarding credit.
- [Subsystem notes](build/subsystems.json) associate selected addresses with 14 areas of the game. Use their evidence and confidence to choose a study.
- [Save records and startup fields](research/save-and-startup.md) traces a shared family of 13 virtual methods and the extra Scholar leaves.
- `tools/progress.py` builds the two-edition register and the address map in `docs/`.
- [Matching rules](CONTRIBUTING.md) describe game-free checks, proof of new matches, and how to keep private inputs out of the project.

## Credits and boundaries

The [Fallout 3 decompilation project](https://github.com/momusdigital/f3_decomp) and its [public report](https://f3decomp.com/) inspired this workflow. This project has its own implementation, targets and measurements. Early research and scaffolding were assisted by OpenAI Codex. The project is unaffiliated with FromSoftware and Bandai Namco. All names and trademarks belong to their owners.

Use your own copy for research. Do not upload executables, extracted assets, game bytes, proprietary libraries, analysis databases, screenshots of game material or build outputs. We do not distribute game data or support circumventing protections. No license to third-party material is granted. For corrections or rights concerns, contact the repository owner via GitHub without posting the disputed files.
