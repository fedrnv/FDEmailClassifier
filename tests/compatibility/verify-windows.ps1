# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
param(
    [Parameter(Mandatory)][string]$Scratch,
    [string]$Maturin,
    [switch]$ContractsOnly
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$work = (Resolve-Path -LiteralPath $Scratch).Path
if (!$ContractsOnly -and !$Maturin) { throw 'Supply the local maturin executable for the full check.' }
if ($work -eq $root -or $work.StartsWith("$root\", [StringComparison]::OrdinalIgnoreCase) -or
    !(Test-Path -LiteralPath $work -PathType Container) -or
    (Get-ChildItem -LiteralPath $work -Force)) {
    throw 'Supply an existing empty scratch directory outside the checkout.'
}

function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program exited with code $LASTEXITCODE" }
}

# These accepted commits are independent of candidate-controlled version fields.
$sdkBase = 'd11304da0463c5e800c472a43421b863a2757cf2'
$restBase = '4dee04f7b21a8b66e21568268ff47684a38c9160'
$contracts = [ordered]@{
    'include/fdemailclassifier.h' = $sdkBase
    'schemas/classification-v1.schema.json' = $sdkBase
    'schemas/rest-api-v1.openapi.json' = $restBase
}

function Assert-Contract([string]$Path, [string]$CandidateFile) {
    $expected = Invoke-Checked git @('rev-parse', '--verify', "$($contracts[$Path]):${Path}")
    $actual = Invoke-Checked git @('hash-object', "--path=$Path", '--', $CandidateFile)
    if ($actual -cne $expected) {
        throw "v1 contract changed at $Path. Compatibility and public version review required."
    }
}

function Assert-GateRejectsChange([string]$Path, [string]$Old, [string]$New) {
    $file = Join-Path $work ('invalid-' + (Split-Path -Leaf $Path))
    $sourceHash = (Get-FileHash -LiteralPath $Path).Hash
    $source = [IO.File]::ReadAllText((Join-Path $root $Path))
    if (!$source.Contains($Old)) { throw "Negative anchor missing in $Path" }
    [IO.File]::WriteAllText($file, $source.Replace($Old, $New))
    try {
        try {
            Assert-Contract $Path $file
        } catch {
            if ($_.Exception.Message -cnotlike "v1 contract changed at $Path.*") { throw }
            if ((Get-FileHash -LiteralPath $Path).Hash -cne $sourceHash) {
                throw "Gate changed accepted input $Path"
            }
            Assert-Contract $Path $Path
            Write-Output "PASS: same-version incompatible $Path rejected and original preserved"
            return
        }
        throw "Gate accepted incompatible input for $Path"
    } finally {
        Remove-Item -LiteralPath $file
    }
}

$previousOffline = $env:CARGO_NET_OFFLINE
Push-Location -LiteralPath $root
try {
    $env:CARGO_NET_OFFLINE = 'true'
    $candidate = Invoke-Checked git @('rev-parse','HEAD')
    $hostTarget = (Invoke-Checked rustc @('-vV')) | Select-String '^host: '
    if ("$hostTarget" -cne 'host: x86_64-pc-windows-msvc') {
        throw 'This gate requires Windows x64 MSVC. See the Linux invocation in the compatibility guide.'
    }

    Write-Output "Compatibility source $candidate SDK baseline $sdkBase REST baseline $restBase"
    foreach ($path in $contracts.Keys) { Assert-Contract $path $path }
    Assert-GateRejectsChange 'include/fdemailclassifier.h' 'typedef uint64_t FdecHandle;' 'typedef uint32_t FdecHandle;'
    Assert-GateRejectsChange 'schemas/classification-v1.schema.json' '"finance"' '"finance_removed"'
    Assert-GateRejectsChange 'schemas/rest-api-v1.openapi.json' '"/v1/classify"' '"/v1/classify-removed"'

    if ($ContractsOnly) { return }
    $maturinExe = (Resolve-Path -LiteralPath $Maturin).Path
    $archive = Join-Path $work 'sdk-baseline.tar'
    $old = Join-Path $work 'sdk-baseline'
    $oldTarget = Join-Path $work 'old-target'
    $target = Join-Path $work 'target'
    $consumers = Join-Path $work 'consumers'
    $wheelTarget = Join-Path $work 'wheel-target'
    $wheelDirectory = Join-Path $work 'wheel'
    [void][IO.Directory]::CreateDirectory($old)
    [void][IO.Directory]::CreateDirectory($consumers)
    Invoke-Checked git @(
        'archive', '--format=tar', "--output=$archive", $sdkBase, '--', 'Cargo.toml',
        'Cargo.lock', 'rust-toolchain.toml', 'crates', 'examples/rust', 'docs/sdk/rust',
        'schemas', 'include', 'bindings/cpp', 'tests/conformance', 'training/baseline/prompt.py'
    )
    Invoke-Checked tar.exe @('-xf', $archive, '-C', $old)

    $build = @('build','--locked','--offline','-p','fdemailclassifier-ffi','--lib',
        '--features','synthetic-fixtures','--target-dir')
    Push-Location -LiteralPath $old
    try { Invoke-Checked cargo ($build + @($oldTarget)) }
    finally { Pop-Location }

    Invoke-Checked cargo ($build + @($target))
    Invoke-Checked cargo @('run','--locked','--offline','-p','fdemailclassifier-ffi',
        '--target-dir',$target,'--features','synthetic-fixtures','--bin','generate-header','--','--check')
    Invoke-Checked cargo @('test','--locked','--offline','-p','fdemailclassifier-core',
        '--target-dir',$target,'schema::tests')

    $dll = 'fdemailclassifier_ffi.dll'
    $oldDll = Join-Path $oldTarget "debug/$dll"
    $currentDll = Join-Path $target "debug/$dll"
    $oldImport = "$oldDll.lib"
    $exports = [regex]::Matches([IO.File]::ReadAllText((Join-Path $root 'include/fdemailclassifier.h')),
        '(?m)^FDEC_API[ \t]+[^\r\n]*?\b(fdec_\w+)\(') | ForEach-Object { $_.Groups[1].Value }
    $stableExports = @($exports | Where-Object { $_ -clike 'fdec_v1_*' } | Sort-Object)
    function Get-FdecExports([string]$Library) {
        Invoke-Checked llvm-readobj @('--coff-exports',$Library) |
            Select-String '^\s+Name: (\S+)\s*$' |
            ForEach-Object { $_.Matches[0].Groups[1].Value } | Sort-Object
    }

    $ordinaryTarget = Join-Path $work 'ordinary-target'
    Invoke-Checked cargo @('build','--locked','--offline','-p','fdemailclassifier-ffi',
        '--target-dir',$ordinaryTarget,'--lib','--no-default-features')
    $ordinaryDll = Join-Path $ordinaryTarget "debug/$dll"
    if (!$stableExports.Count -or (Compare-Object $stableExports @(Get-FdecExports $ordinaryDll) -CaseSensitive) -or
        (Compare-Object @($exports | Sort-Object) @(Get-FdecExports $currentDll) -CaseSensitive)) {
        throw 'The loaded ABI export surface differs from the accepted header'
    }
    Write-Output 'PASS: actual DLL exports match the stable ABI and fixture access is opt-in'
    Push-Location -LiteralPath $consumers
    try {
        Invoke-Checked clang @('-std=c11','-Wall','-Wextra','-Werror',
            '-DFDEC_ENABLE_SYNTHETIC_FIXTURES','-I',"$old/include",
            "$old/tests/conformance/probe.c",$oldImport,'-o','probe-c.exe')
        Invoke-Checked clang-cl @('/std:c++17','/EHsc','/W4','/WX','/DFDEC_ENABLE_SYNTHETIC_FIXTURES',
            "/I$old/include","/I$old/bindings/cpp","$old/tests/conformance/probe.cpp",
            '/Fe:probe-cpp.exe','/link',$oldImport)
        $fixture = @('Synthetic subject','Synthetic body','""','0')
        $expected = @{}
        $programs = @('.\probe-c.exe','.\probe-cpp.exe')
        Copy-Item -LiteralPath $oldDll -Destination $dll
        foreach ($program in $programs) {
            $expected[$program] = (Invoke-Checked $program ($fixture + 'classify')) -join "`n"
            $expected["$program cancel"] = (Invoke-Checked $program ($fixture + 'cancel')) -join "`n"
        }
        Copy-Item -LiteralPath $currentDll -Destination $dll -Force
        foreach ($program in $programs) {
            $observed = (Invoke-Checked $program ($fixture + 'classify')) -join "`n"
            $cancelled = (Invoke-Checked $program ($fixture + 'cancel')) -join "`n"
            if ($observed -cne $expected[$program] -or $cancelled -cne $expected["$program cancel"]) {
                throw "The current DLL changed the published consumer behavior for $program"
            }
        }
        Write-Output 'PASS: historical C11 and C++17 binaries work after an in-place DLL upgrade'
    } finally { Pop-Location }

    $python = Invoke-Checked py @('-3.13','-I','-B','-c','import sys; print(sys.executable)')
    Invoke-Checked $maturinExe @('build','--offline','--locked','--manifest-path',
        'bindings/python/Cargo.toml','--features','synthetic-fixtures','--interpreter',$python,
        '--target-dir',$wheelTarget,'--out',$wheelDirectory)
    $wheel = @(Get-ChildItem -LiteralPath $wheelDirectory -Filter '*.whl' -File)
    if ($wheel.Count -ne 1) { throw 'Expected one current synthetic wheel' }
    Invoke-Checked $python @('-I','-B','tests/conformance/run.py','--wheel',$wheel[0].FullName)
    foreach ($path in $contracts.Keys) { Assert-Contract $path $path }
    Write-Output 'PASS: Windows x64 compatibility and standalone SDK integration'
} finally {
    $env:CARGO_NET_OFFLINE = $previousOffline
    Pop-Location
}
