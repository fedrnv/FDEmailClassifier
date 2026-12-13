# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
param([string]$Root = (Resolve-Path "$PSScriptRoot/../..").Path)

$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $Root
try {
    $rootPath = (Get-Location).Path
    $compiler = (Get-Command clang-cl -ErrorAction Stop).Source
    cargo run --locked -p fdemailclassifier-ffi --bin generate-header -- --check
    if ($LASTEXITCODE -ne 0) { throw 'Generated C header verification failed' }

    cargo build --locked -p fdemailclassifier-ffi --lib --features synthetic-fixtures
    if ($LASTEXITCODE -ne 0) { throw 'Synthetic fixture DLL build failed' }

    $targetRoot = if ($env:CARGO_TARGET_DIR) {
        [IO.Path]::GetFullPath($env:CARGO_TARGET_DIR)
    } else {
        Join-Path $rootPath 'target'
    }
    $debug = Join-Path $targetRoot 'debug'
    $importLibrary = Join-Path $debug 'fdemailclassifier_ffi.dll.lib'
    $buildDir = Join-Path $debug ("fdec-cpp-" + [Guid]::NewGuid().ToString('N'))
    $null = New-Item -ItemType Directory -Path $buildDir
    Push-Location -LiteralPath $buildDir
    try {
        Copy-Item -LiteralPath (Join-Path $debug 'fdemailclassifier_ffi.dll') -Destination .
        & $compiler /std:c++17 /EHsc /W4 /WX /DFDEC_ENABLE_SYNTHETIC_FIXTURES `
            "/I$rootPath/include" "/I$rootPath/bindings/cpp" `
            "$rootPath/examples/cpp/example.cpp" "$rootPath/examples/cpp/smoke.cpp" `
            /Fe:fdec-cpp.exe /link $importLibrary
        if ($LASTEXITCODE -ne 0) { throw 'C++17 DLL consumer compilation failed' }

        # Each process owns independent synthetic worker reservations.
        & .\fdec-cpp.exe
        if ($LASTEXITCODE -ne 0) { throw 'C++ ownership consumer failed' }
        foreach ($scenario in '--unwind', '--cancel', '--example') {
            & .\fdec-cpp.exe $scenario
            if ($LASTEXITCODE -ne 0) { throw "C++ consumer failed for $scenario" }
        }
    } finally {
        Pop-Location
        $resolvedBuildDir = (Resolve-Path -LiteralPath $buildDir).Path
        $resolvedDebug = (Resolve-Path -LiteralPath $debug).Path
        if ((Split-Path -Parent $resolvedBuildDir) -ne $resolvedDebug) {
            throw 'Verification directory is outside the target debug directory'
        }
        Remove-Item -LiteralPath $resolvedBuildDir -Recurse
    }

    cargo build --locked -p fdemailclassifier-ffi --lib --no-default-features
    if ($LASTEXITCODE -ne 0) { throw 'Default DLL build failed' }
} finally {
    Pop-Location
}
