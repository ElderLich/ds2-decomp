# Contributing to a match

[Function register](https://elderlich.github.io/ds2-decomp/#functions) · [Scope](SCOPE.md) · [Compiler study](COMPILER.md) · [Static evidence](research/static-analysis.md)

## Choose a study

Start with `original`, the 32-bit Windows archive. Its retail status remains unresolved. Scholar is a separate 64-bit target. Search existing issues before claiming a function. Include the edition, relative virtual address (RVA) and proposed extent. Each image has its own address space. The virtual address (VA) equals its preferred image base plus the RVA.

The register works offline by opening `docs/index.html`. **Tracked** shows C++ assignments. **Classified** includes subsystem leads with confidence and supporting evidence. **Inventory** includes provisional and excluded entries. Search a symbol, owner, or hexadecimal address. Prefix an ambiguous address with `rva:` or `va:`. For example, `rva:0x4016B0` and `va:0x4016B0` identify different entries in the original build. Expand a row for a direct link.

Contributors without a matching game image can improve the documentation, tools and synthetic tests. Check a clean checkout from the repository root with Python 3.10 or later. A full Git clone is needed only for the historical check.

~~~powershell
python -B -m unittest discover -s tests
python -B tools/progress.py
python -B tools/progress.py --check-history
~~~

## Identify your reference

Use a private research copy you own. Never modify an installed game. Keep your binaries, listings, databases and reports outside the checkout. Set `DS2_ORIGINAL` and `DS2_SCHOLAR` to your file paths in the current PowerShell session. Check an available target against [the manifest](build/targets.json).

~~~powershell
$targets = Get-Content -Raw build/targets.json | ConvertFrom-Json
(Get-FileHash -LiteralPath $env:DS2_ORIGINAL -Algorithm SHA256).Hash -eq $targets.original.sha256
(Get-FileHash -LiteralPath $env:DS2_SCHOLAR -Algorithm SHA256).Hash -eq $targets.scholar.sha256
~~~

A false result identifies a different image. Keep the existing fingerprints intact. The original uses VS 2010 SP1 x86. Scholar uses VS 2012 Update 4 x64. Set `DS2_CL_X86` and `DS2_CL_X64` to specific compiler paths or pass `--cl`. Otherwise the matcher searches via `vswhere` and PATH. Reproduce the baseline before editing.

The [verification record](build/verified.json) identifies the compiler driver, front end and back end by hash. Local experiments may use other builds. Generating public results requires the exact toolchain identity for that edition in `build/targets.json`. Treat a toolchain change as a reviewed experiment. Keep source fixed, document the before and after results and check every prior match.

~~~powershell
python -B tools/match.py original --image $env:DS2_ORIGINAL
python -B tools/match.py scholar --image $env:DS2_SCHOLAR
~~~

## Contribute a Network Test observation

Follow [the PS3 verification steps](research/network-test.md#reproduce-the-measurements). Start with an unmodified private copy of the supported build outside the checkout. Use the optional PC arguments to check shared identifiers when you have those images. Report the title ID, build version, affected tables, counts and confidence. Compare fields by their references before assuming that offsets carry over across platforms.

Use synthetic fixtures to test any new parser behavior. Publish only reviewed metadata and independently written tools. Keep console packages, executables, resources and localized strings private. A different Network Test revision needs a separate identity. Never put console rows in the PC inventories or count archive records as functions.

## Establish a function

1. Check both ends of a proposed function using control flow, callers, virtual slots or unwind information. Record the evidence in words. Follow [the scope rules](SCOPE.md) for conflicting boundaries.
2. Write independent, readable C++. Describe inferred names, field offsets, calling convention and remaining uncertainty. Preserve opaque fields where evidence ends. Do not use embedded code, assembly substitutions, padding tricks or forced success.
3. List each public function once per translation unit in `build/targets.json`. Use a unique stem such as `method@Class`. A virtual binding needs the table RVA, owner and zero-based slot. Overloaded stems and shared code sections are unsupported. Start a candidate with status `work`.
4. Add well-supported subsystem evidence to [the inventory](build/subsystems.json). Use one primary group per RVA per edition. Give an owner, evidence and confidence of `high` or `medium`. A classification alone earns no credit.
5. Compare both targets. Report the first differing offset, number of differing positions for equal lengths, or unresolved relocation. State how any proposed semantics were inferred. Equal lengths alone prove little.

Only one full, independently compiled function section matching the entire reviewed candidate earns credit. Relocations, fragmentation and disputed boundaries stay open. The matcher rejects regressions against accepted entries. A reviewer must independently confirm new matches against the pinned image before approval.

## Record a reviewed result

After review, update the accepted status in the manifest and rerun both comparisons. Even a manifest change affects the fingerprints. Use new paths for every run. These commands create a separate private folder in the system temporary directory.

~~~powershell
$work = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
$x86 = Join-Path $work.FullName 'original.json'
$x64 = Join-Path $work.FullName 'scholar.json'
python -B tools/match.py original --image $env:DS2_ORIGINAL --report $x86
python -B tools/match.py scholar --image $env:DS2_SCHOLAR --report $x64
python -B tools/progress.py --record $x86 $x64
python -B tools/progress.py
python -B -m unittest discover -s tests
~~~

If you have only one image, submit the available evidence and state which comparison remains. Maintainers need fresh reports for both editions before accepting a source or recipe change. Keep raw reports private.

## Maintain the website and history

GitHub Pages publishes `main/docs`. The generator derives the site from the two validated reports, the inventory and research metadata. After a subsystem-only update, use `python -B tools/progress.py --refresh`. Editing the generated data by hand will fail verification.

To preserve a milestone, run `python -B tools/progress.py --snapshot HEAD` while HEAD names the previously verified commit, before replacing its reports. Use `--record` for the next pair of comparisons or `--refresh` for a history-only change. The historical check reads committed Git blobs without executing older code. It rejects a changed image, a lost exact RVA or a different size at an accepted address. Historical counts use each checkpoint's own reports, so changes to provisional boundaries cannot reassign old credit.

The optional browser test needs Node.js, Playwright and Chromium. Use an existing installation accessible to Node. Set `DS2_BROWSER` if you prefer a specific Chromium executable and `DS2_SHOTS` to a private screenshot directory if desired. The default test opens local files only. Run the second command after the Pages deployment finishes.

~~~powershell
node tests/site.cjs
node tests/site.cjs https://elderlich.github.io/ds2-decomp/
~~~

## Review and automation

- Check the staged diff and exclude private paths, game bytes, game files, symbols copied from dumps, extracted assets, build products, proprietary tools and analysis databases from all public material. Explain source and layout changes, exact byte counts, unresolved rows and toolchain details.
- Maintainers review changes to the manifest, matcher, scope, toolchain and publication process. Use only material you are entitled to contribute. No third-party license or dedication is presumed.
- Enable the optional pre-push check with `git config core.hooksPath .githooks` after inspecting it. It runs Python tests and verifies the generated site.
- [The CI template](ci/check.yml) is dormant. To activate it, a maintainer with workflow write access must review the pinned checkout action, verify repository Actions policy permits it and add the file under [`.github/workflows/`](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax). Classic OAuth tokens need the [workflow scope](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/scopes-for-oauth-apps). Do not grant the job write access, game files, private runners or secrets.
- Verify a successful dispatch on the default branch and a pull request before making the job required. Public CI can validate synthetic fixtures, report consistency, history and JavaScript syntax. A local comparison remains necessary for binary evidence.
