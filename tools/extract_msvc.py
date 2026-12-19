"""Extract signed VC10 SP1 x86 or VC11 Update 4 x64 C++ tools from local Microsoft packages."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_SHA256 = '46497a249dac03f8a6d6b4f4a737546246752ca751ae16c34127a1d784232645'
CAB_SHA256 = '8ab7df58b5fd4f62caefb415c58bbfb5f25c8820284efc6c2b5aca98fee19d37'
SUFFIX = '.3643236F_FC70_11D3_A536_0090278A1BB8'
VC10 = {
    'FL_cl_exe_7279_x86_ln': 'cl.exe',
    'FL_c1xx_dll_67102_67102_x86_ln': 'c1xx.dll',
    'FL_c2_dll_11003_x86_ln': 'c2.dll',
    'FL_msobj71_dll_1_60033_x86_ln': 'msobj100.dll',
    'FL_mspdb71_dll_2_60032_x86_ln': 'mspdb100.dll',
    'FL_clui_dll_95594_95594_x86_enu': '1033/clui.dll',
}
VC11_CORE_SHA256 = 'd82a4f093cf51d73b583498e0aad14d91cc9e4d6fcfbad58b9af8c82e42a3da2'
VC11_RES_SHA256 = 'ac366fd7d15ecd7384a71a0aee09381ca1fdeed0257d53ffb80d1899c3f976cb'
VC11 = {
    'WinC_compiler_x86_amd64_cl.exe_F': 'cl.exe',
    'WinC_compiler_x86_amd64_c1xx.dll_F': 'c1xx.dll',
    'WinC_compiler_x86_amd64_c2.dll_F': 'c2.dll',
    'WinC_compiler_x86_msobj110.dll_F': 'msobj110.dll',
    'WinC_compiler_project_x86_mspdb110.dll_F': 'mspdb110.dll',
}
VC11_RES = {'WinC_compiler_core_x86_amd64_clui.dll_F_enu': '1033/clui.dll'}


def microsoft_signed(*paths):
    shell = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    check = r"""
    $ErrorActionPreference = 'Stop'
    Import-Module "$PSHOME\Modules\Microsoft.PowerShell.Security\Microsoft.PowerShell.Security.psd1"
    foreach ($file in $env:DS2_VERIFY_FILES -split '\n') {
        $sig = Get-AuthenticodeSignature -LiteralPath $file
        if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch '^CN=Microsoft Corporation,') {
            throw "Expected a valid Microsoft signature on $file"
        }
    }
    """
    env = dict(os.environ, DS2_VERIFY_FILES='\n'.join(map(str, paths)))
    subprocess.run([shell, '-NoProfile', '-NonInteractive', '-Command', check], env=env, check=True)


def verify(path, expected):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f'Unexpected SHA-256 for {path.name}')
    microsoft_signed(path)


def extract(version, packages, destination, seven_zip):
    if sys.platform != 'win32':
        raise ValueError('Windows is required for Authenticode verification')
    if os.path.lexists(destination):
        raise ValueError('Destination must be new')
    parent = destination.parent.resolve(strict=True)
    if any(p == ROOT or (p / '.git').exists() for p in (parent, *parent.parents)):
        raise ValueError('Choose a private destination outside any repository')
    seven_zip = seven_zip.resolve(strict=True)
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        stage = Path(tmp)
        command = [seven_zip, 'e', '-bso0', '-bsp0']
        if version == 'vc10':
            local = stage / 'KB2519277.exe'
            shutil.copyfile(packages[0], local)
            verify(local, PACKAGE_SHA256)
            cab = stage / 'vc_stdx86.cab'
            subprocess.run([*command, local.name, cab.name], cwd=stage, check=True)
            cabinets = [(cab, CAB_SHA256, {k + SUFFIX: v for k, v in VC10.items()})]
        elif version == 'vc11':
            core, resources = stage / 'core.cab', stage / 'resources.cab'
            shutil.copyfile(packages[0], core)
            shutil.copyfile(packages[1], resources)
            cabinets = [(core, VC11_CORE_SHA256, VC11), (resources, VC11_RES_SHA256, VC11_RES)]
        else:
            raise ValueError('Unknown toolchain')
        tools = stage / 'bin'
        (tools / '1033').mkdir(parents=True)
        for cab, expected, files in cabinets:
            verify(cab, expected)
            subprocess.run([*command, cab.name, *files], cwd=stage, check=True)
            for key, name in files.items():
                (stage / key).rename(tools / name)
        microsoft_signed(*(tools / name for _, _, files in cabinets for name in files.values()))
        tools.rename(parent / destination.name)  # On Windows, fails if the target already exists.


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='version', required=True)
    for version, count, help_text in [('vc10', 1, 'VC-Compiler-KB2519277.exe'),
                                      ('vc11', 2, 'vc_CompilerCore86.cab and vc_CompilerCore86Res.cab')]:
        sub = commands.add_parser(version, help=help_text)
        sub.add_argument('packages', type=Path, nargs=count, help=help_text)
        sub.add_argument('destination', type=Path, help='New directory under an existing private folder')
        sub.add_argument('--seven-zip', type=Path, required=True, help='Trusted local 7z.exe')
    args = parser.parse_args()
    try:
        extract(args.version, args.packages, args.destination, args.seven_zip)
    except subprocess.CalledProcessError as error:
        sys.exit(f'{error.cmd[0].name} failed during extraction or signature verification')
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    print(args.destination / 'cl.exe')
