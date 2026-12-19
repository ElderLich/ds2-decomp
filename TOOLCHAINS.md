# Historical C++ compilers

Use your existing historical compiler or prepare a private copy for these header-free comparisons. Review Microsoft's terms before use. Keep the packages and extracted files outside Git. Only use these retired toolchains with trusted sources.

The optional [extraction helper](tools/extract_msvc.py) takes local files, a **new** destination under an existing private directory, and a trusted 7-Zip executable. It checks SHA-256 on all inputs and cabinet files. Windows verifies Microsoft signatures on every archive and all six extracted components before the new directory appears. The helper refuses existing destinations and repository paths. It never runs the installers or changes system settings. Neither compiler needs a linker or SDK headers for this project.

These trials used Windows PowerShell for Authenticode, Python 3.10+ and 7-Zip 26.06. Both compiler processes are x86, including the Scholar cross-compiler. Check that the appropriate [Microsoft x86 runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist/) is present. The trials used existing VC10 runtime 10.0.40219.473 and VC11 runtime 11.0.51106.1.

## Original x86

Use Microsoft's English [KB2519277 for Windows SDK 7.1](https://www.microsoft.com/en-us/download/details.aspx?id=4422) package `VC-Compiler-KB2519277.exe` (126,890,440 bytes, SHA-256 `46497a249dac03f8a6d6b4f4a737546246752ca751ae16c34127a1d784232645`). Its installer targets SDK 7.1 systems. The helper reads it as an archive and extracts selected members of `vc_stdx86.cab`. The driver reports `16.00.40219.01 for 80x86`.

~~~powershell
$package = Read-Host "Path to Microsoft's KB2519277 executable"
$sevenZip = Read-Host "Path to 7z.exe"
$tools = Join-Path $env:LOCALAPPDATA 'DS2-VC10-x86'
python -B tools/extract_msvc.py vc10 $package $tools --seven-zip $sevenZip
if ($LASTEXITCODE -ne 0) { throw 'VC10 extraction failed' }
$env:DS2_CL_X86 = Join-Path $tools 'cl.exe'
$env:DS2_ORIGINAL = Read-Host "Path to your original research copy"
python -B tools/match.py original --image $env:DS2_ORIGINAL
~~~

## Scholar x64

The [Visual Studio 2012 Update 4 release](https://learn.microsoft.com/en-us/visualstudio/releases/2012/vs2012-update4-vs) supplied the x86-hosted x64 driver `17.00.61030 for x64`. Obtain these two cabinets from your local copy of [Microsoft's Update 4 disc](https://download.microsoft.com/download/D/4/8/D48D1AC2-A297-4C9E-A9D0-A218E6609F06/VSU4/VS2012.4.iso). The table records the inclusive byte ranges for the **2,509,815,808-byte** ISO, for readers using HTTP range requests. Check both file digests even when using that version.

| File under `packages/` | ISO byte range | SHA-256 |
|---|---|---|
| `vc_compilercore86/vc_CompilerCore86.cab` | 1469833216–1483378339 | `d82a4f093cf51d73b583498e0aad14d91cc9e4d6fcfbad58b9af8c82e42a3da2` |
| `vc_compilercore86res/enu/vc_CompilerCore86Res.cab` | 2436055040–2436363827 | `ac366fd7d15ecd7384a71a0aee09381ca1fdeed0257d53ffb80d1899c3f976cb` |

The signed [Update 4 bootstrapper](https://download.microsoft.com/download/D/4/8/D48D1AC2-A297-4C9E-A9D0-A218E6609F06/VSU4/VS2012.4.exe) (version 11.0.61030.0, SHA-256 `8c95bd32fe9a4fbd733704bdfb6b6fdaf63f896686156251befef14dc26fe2a0`) contains the package manifest in archive member `0`. Both file sizes and manifest digests agreed. The direct cabinet redirects returned HTTP 400 during the test, so the trial used the two disc ranges. Both cabinet signatures validated against the Microsoft Corporation certificate with thumbprint `108E2BA23632620C427C570B6D9DB51AC31387FE`.

~~~powershell
$core = Read-Host "Path to vc_CompilerCore86.cab"
$resources = Read-Host "Path to vc_CompilerCore86Res.cab"
$sevenZip = Read-Host "Path to 7z.exe"
$tools = Join-Path $env:LOCALAPPDATA 'DS2-VC11-x64'
python -B tools/extract_msvc.py vc11 $core $resources $tools --seven-zip $sevenZip
if ($LASTEXITCODE -ne 0) { throw 'VC11 extraction failed' }
$env:DS2_CL_X64 = Join-Path $tools 'cl.exe'
$env:DS2_SCHOLAR = Read-Host "Path to your Scholar research copy"
python -B tools/match.py scholar --image $env:DS2_SCHOLAR
~~~

Reuse the extracted tools by setting `DS2_CL_X86` or `DS2_CL_X64` to the appropriate `cl.exe` in later sessions. Compiler fingerprints and effective flags are retained by the [comparison reports](build/verified.json).
