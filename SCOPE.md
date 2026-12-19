# Reference boundaries

## How this project differs from a finished matching repository

The Fallout 3 reference has a mature manifest and compares changes against an established baseline. Here, discovery is still in progress. A new match requires a direct comparison with a particular local image. Rebuilding the current source successfully is only one part of that proof.

The inventory derives from IDA 9.2 function starts and main-chunk lengths. The compiler comparison uses MSVC 14.52.37025 tools. PE linker fields 10.0 and 11.0 are provenance clues. They do not prove which compiler version built a particular function. We make no claim of an original toolchain match.

| Inventory status | Use |
|---|---|
| candidate | Single contiguous entry in the main code section. Its boundary is provisional. |
| split | Multiple chunks. The recorded span covers the primary chunk only. |
| lib / thunk | Recognized library routine or forwarding stub. |
| outside | Outside the primary code section. |
| review | Conflicting boundaries, held outside the progress calculation. |

For Scholar, an additional virtual entry at RVA 0x140450 falls inside a proposed start at 0x140447. The first address comes from a table and the other from static analysis. Both rows are held for review. Counting this pair as two separate functions would inflate coverage.

## First study

The original 32-bit kindling controller tests action 13. The ordinary bonfire opening request uses action 14. These are separate dispatch paths. The original controller check and context flag clear match locally. In the Scholar build a row accessor matches, while the same C++ on the earlier build uses a different register order. Identical lengths do not count as identical code.

The original menu's row-retention helper remains open. Its proposed field layout and return value are working hypotheses. The two row flag setters compile to the right lengths but different instructions with this toolchain.

## Where to go next

Review the original row accessors and menu flag setter. Establish trusted relocation targets for cross-function calls before expanding into the menu factory. Develop synthetic tests for each new relocation type. Identify a separate, verifiable retail reference before accepting retail-specific submissions. Never use executable size alone as proof of identity.
