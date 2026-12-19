# Contributing to a match

## Before writing code

1. Start with the original Windows edition. Choose one entry from the [register](https://elderlich.github.io/ds2-decomp/#functions). Search for an existing issue before claiming work. Include the edition and VA in the title.
2. Check the SHA-256 against `build/targets.json`. Keep your files, assembly listings and disassembler databases outside the checkout.
3. Establish both ends of a function using control flow and callers. Check virtual slots where applicable. Record the evidence in words. Use the RVA as the stable key. The image base plus the RVA gives the VA.

## What qualifies

Use original, readable C++ and ordinary compiler options. Explain inferred names, unknown offsets, compiler version and calling convention. Raw bytes, assembly substitutions, opaque blobs, padding tricks and forced success do not qualify. No game data, original code dumps, compiler binaries, objects, databases or archives in issues, branches or pull requests.

Each translation unit lists every public function exactly once. Overloaded names and shared code sections are currently unsupported. A symbol stem takes the form `method@Class`. A virtual binding also needs its table RVA and zero-based slot. We require a unique address, agreement with its recorded extent and matching bytes for the full independent code section. Unresolved relocations, fragmented functions and disputed boundaries stay open. A human reviewer must verify a new match against the pinned image before marking it exact.

## Checks and reporting

Run the tests and both local comparisons in the README. Use separate new filenames to record the two results. An expected exact match must never disappear silently.

~~~powershell
python -B tools/match.py original --image $env:DS2_ORIGINAL --report ..\check32.json
python -B tools/match.py scholar --image $env:DS2_SCHOLAR --report ..\check64.json
~~~

For a newly confirmed match, update its status in the target manifest after review. Repeat both comparisons. Rebuild the public record from the fresh reports.

~~~powershell
python -B tools/progress.py --record ..\check32.json ..\check64.json
python -B tools/progress.py
python -B -m unittest discover -s tests
~~~

The site is plain HTML, CSS and JavaScript. GitHub Pages publishes `main/docs`. The optional local check runs before pushes after `git config core.hooksPath .githooks`. It validates metadata and tests. No game image goes to a build service. The included CI example is a template for maintainers with workflow permission.

## Review checklist

- Give the target, original address, compiler version, flags, exact bytes counted and remaining uncertainties.
- Explain changes to types and shared layouts. Compare every affected build.
- Keep the evidence for different editions separate. Never import another build's addresses.
- Include updated verification metadata when a source file changes. Do not edit the generated JavaScript data by hand.
- Reviewers should reproduce matches on their own machines. Manifest, matcher, scope, toolchain and publication changes need separate maintainer review.
- Use only material you are entitled to contribute. No third-party license or dedication is presumed.
