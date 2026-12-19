# Dark Souls II · Decompilation

[Progress and function register](https://elderlich.github.io/ds2-decomp/) · [Contributing](CONTRIBUTING.md) · [Scope](SCOPE.md)

A small, independent PC preservation project. We write C++ for individual functions and test whether a local compiler reproduces the machine code of a specific executable. The first study focuses on the bonfire interface. It produces comparison results and no playable build.

## Two separate targets

| Target | Reference | Architecture | Exact functions | Matched bytes |
|---|---|---|---:|---:|
| `original` | Windows archive dated 6 March 2014 | x86 | 5 | 54 |
| `scholar` | Scholar of the First Sin, file version 1.0.3.0 | x64 | 4 | 41 |

The 32-bit build is our primary target. Its label and PE timestamp agree. Its relationship to the initial retail release is unresolved. A different executable needs a new fingerprint and its own inventory. The two totals never merge.

There are 60,818 original and 90,522 Scholar candidate spans. These are provisional boundaries from static analysis. They can include runtime code and misidentified fragments. Only manually associated functions with an independently compiled byte match count toward progress. See [the two image fingerprints and function assignments](build/targets.json) and [the verification record](build/verified.json).

## Try a local comparison

Use a Windows machine, Python 3.10 or later, Visual C++ build tools with the x86 and x64 compilers and your own matching reference image. Keep the executable outside the repository. No third-party Python packages are needed.

~~~powershell
python -B tools/match.py original --image "D:\YourCopy\DarkSoulsII.exe"
python -B tools/match.py scholar --image "D:\YourOtherCopy\DarkSoulsII.exe"
~~~

The matcher checks the entire file's SHA-256 and architecture before compiling. It can discover the latest local MSVC installation using vswhere. Override it with `--cl` or `DS2_CL_X86` and `DS2_CL_X64`. The current comparison used the 14.52.37025 tools directory. Other compilers may choose different instruction sequences. No solver, disassembler or IDA installation is needed for these checks.

Use `--report` with a **new** file path to keep a metadata-only report. Each run builds in a temporary directory, reads object files and checks complete function spans in the file-backed code section. The reference executable and the generated code are never run. Open rows may differ. The command exits unsuccessfully if an accepted match regresses, an assigned symbol disappears, or an input fails verification.

## Without a game image

~~~powershell
python -B -m unittest discover -s tests
python -B tools/progress.py
~~~

These checks validate the target inventory, synthetic fixtures, source fingerprints and generated site. Only a separate local comparison with an owned image establishes a new byte match. Open `docs/index.html` directly for the same interactive register as GitHub Pages.

## How to read the tree

- `src/` contains partial C++ views with descriptive names. Unknown fields are left opaque.
- `build/*.tsv` records the relative virtual address in hexadecimal, span in decimal bytes and analysis classification. No instruction bytes are stored.
- `tools/match.py` reads PE images and Microsoft COFF objects. It refuses to award credit for an unresolved relocation.
- `tools/progress.py` builds the two-edition register and the address map in `docs/`.
- [Matching rules](CONTRIBUTING.md) describe game-free checks, proof of new matches, and how to keep private inputs out of the project.

## Credits and boundaries

The [Fallout 3 decompilation project](https://github.com/momusdigital/f3_decomp) and its [public report](https://f3decomp.com/) inspired this workflow. This project has its own implementation, targets and measurements. Early research and scaffolding were assisted by OpenAI Codex. The project is unaffiliated with FromSoftware and Bandai Namco. All names and trademarks belong to their owners.

Use your own copy for research. Do not upload executables, extracted assets, game bytes, proprietary libraries, analysis databases, screenshots of game material or build outputs. We do not distribute game data or support circumventing protections. No license to third-party material is granted. For corrections or rights concerns, contact the repository owner via GitHub without posting the disputed files.
