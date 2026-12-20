# SPDX-License-Identifier: Apache-2.0
# Compile and package development outputs without running product programs.
param(
    [Parameter(Mandatory)][ValidateSet('x86_64-unknown-linux-gnu','x86_64-pc-windows-msvc','aarch64-apple-darwin')][string]$Target,
    [Parameter(Mandatory)][string]$Output
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Invoke-Tool([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed with exit code $LASTEXITCODE" }
}

$destination = [IO.Path]::GetFullPath($Output)
$parent = Split-Path -Parent $destination
if (!$parent -or !(Test-Path -LiteralPath $parent -PathType Container)) {
    throw 'The output parent must already exist'
}
if (Get-Item -LiteralPath $destination -Force -ErrorAction SilentlyContinue) {
    throw "Output already exists: $destination"
}
$compiler = (Invoke-Tool rustc @('+1.98.0','-vV')) -join "`n"
if ($compiler -notmatch "(?m)^host: $([regex]::Escape($Target))$") {
    throw "Rust host does not match $Target"
}

$root = (Resolve-Path "$PSScriptRoot/../..").Path
$work = Join-Path $parent ([IO.Path]::GetRandomFileName())
$staged = Join-Path $work 'packages'
$targetDir = Join-Path $work 'cargo'
$native = Join-Path $work 'native'
$venv = Join-Path $work 'venv'
$wheelDir = Join-Path $staged 'python'
$nativeDir = Join-Path $staged 'c-cpp'
New-Item -ItemType Directory -Path $wheelDir,$nativeDir | Out-Null
Write-Host "Build intermediate directory: $work"

Push-Location $root
try {
    Invoke-Tool cargo @('+1.98.0','build','--locked','--release','--target',$Target,
        '--target-dir',$targetDir,'-p','fdemailclassifier-core','-p','fdemailclassifier-ffi',
        '-p','fdemailclassifier-example')
    $compiled = Join-Path $targetDir "$Target/release"
    $import = ''
    switch ($Target) {
        'x86_64-pc-windows-msvc' {
            $library = 'fdemailclassifier_ffi.dll'
            $static = 'fdemailclassifier_ffi.lib'
            $import = Join-Path $compiled 'fdemailclassifier_ffi.dll.lib'
        }
        'x86_64-unknown-linux-gnu' {
            $library = 'libfdemailclassifier_ffi.so'
            $static = 'libfdemailclassifier_ffi.a'
        }
        'aarch64-apple-darwin' {
            $library = 'libfdemailclassifier_ffi.dylib'
            $static = 'libfdemailclassifier_ffi.a'
        }
    }
    $configure = @('-S', "$PSScriptRoot", '-B', $native, '-DCMAKE_BUILD_TYPE=Release',
        "-DFDEC_LIBRARY=$(Join-Path $compiled $library)")
    if ($import) { $configure += @('-G','Visual Studio 17 2022','-A','x64',"-DFDEC_IMPORT_LIBRARY=$import") }
    Invoke-Tool cmake $configure
    Invoke-Tool cmake @('--build',$native,'--config','Release')
    foreach ($path in @((Join-Path $compiled $library),(Join-Path $compiled $static),$import,
        'include/fdemailclassifier.h','bindings/cpp/fdemailclassifier.hpp',
        'crates/ffi/README.md','LICENSE','NOTICE','docs/legal/THIRD_PARTY.md','docs/api/dependency-notices')) {
        if ($path) { Copy-Item -LiteralPath $path -Destination $nativeDir -Recurse }
    }

    # Keep workspace-relative compile-time input paths and the lockfile together.
    $sourceZip = Join-Path $staged 'fdemailclassifier-rust-sdk.zip'
    $sourceInputs = @('Cargo.toml','Cargo.lock','rust-toolchain.toml','LICENSE','NOTICE',
        'crates/core/Cargo.toml','crates/core/build.rs','crates/core/src',
        'crates/ffi/Cargo.toml','crates/ffi/README.md','crates/ffi/src',
        'crates/server/Cargo.toml','crates/server/src','examples/rust',
        'docs/sdk/rust/README.md','docs/legal/THIRD_PARTY.md',
        'docs/api/dependency-notices','schemas/classification-v1.schema.json','schemas/rest-api-v1.openapi.json','schemas/examples',
        'training/baseline/prompt.py','training/calibration/fixtures/boundaries-v1.json')
    $sourceEntries = Invoke-Tool git (@('--no-replace-objects','ls-tree','-r','HEAD','--') + $sourceInputs)
    foreach ($entry in $sourceEntries) {
        if ($entry -cnotmatch '^100(644|755) blob [a-f0-9]+	([a-zA-Z0-9_+./-]+)$') {
            throw "Unsupported SDK archive input: $entry"
        }
        $path = $Matches[2]
        if ($path -cnotmatch '(^Cargo\.lock$|^LICENSE$|^NOTICE$|^training/baseline/prompt\.py$|^docs/api/dependency-notices/[^/]+/(?:COPYING|[Ll][Ii][Cc][Ee][Nn][Ss][Ee][a-zA-Z0-9_.-]*)$|\.(toml|rs|md|json|cpp)$|/CMakeLists\.txt$)') {
            throw "Unexpected SDK archive input: $path"
        }
    }
    Invoke-Tool git (@('--no-replace-objects','archive','--format=zip',"--output=$sourceZip",
        '--prefix=fdemailclassifier-rust-sdk/','HEAD','--') + $sourceInputs)
    $nativeZip = Join-Path $staged "fdemailclassifier-c-cpp-$Target.zip"
    Add-Type -AssemblyName System.IO.Compression,System.IO.Compression.FileSystem
    $archive = [IO.Compression.ZipFile]::Open($nativeZip,[IO.Compression.ZipArchiveMode]::Create)
    try {
        foreach ($file in Get-ChildItem -LiteralPath $nativeDir -File -Recurse) {
            $entryName = $file.FullName.Substring($staged.Length+1).Replace('\','/')
            [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive,$file.FullName,$entryName) | Out-Null
        }
    } finally { $archive.Dispose() }

    Invoke-Tool python @('-m','venv',$venv)
    $venvPython = if ($import) { Join-Path $venv 'Scripts/python.exe' } else { Join-Path $venv 'bin/python' }
    Invoke-Tool $venvPython @('-m','pip','--isolated','install','--index-url','https://pypi.org/simple',
        '--only-binary=:all:','--no-deps','--require-hashes','-r',"$PSScriptRoot/maturin.txt")
    Push-Location 'bindings/python'
    try {
        $wheelArguments = @('-m','maturin','build','--release','--locked','--target',$Target,
            '--target-dir',(Join-Path $work 'cargo-python'),'--interpreter',$venvPython,'--out',$wheelDir)
        if ($Target -eq 'x86_64-unknown-linux-gnu') { $wheelArguments += @('--compatibility','off') }
        # The binding uses the same Rust toolchain as the workspace build.
        $previousToolchain = [Environment]::GetEnvironmentVariable('RUSTUP_TOOLCHAIN','Process')
        try {
            $env:RUSTUP_TOOLCHAIN = '1.98.0'
            Invoke-Tool $venvPython $wheelArguments
        } finally {
            [Environment]::SetEnvironmentVariable('RUSTUP_TOOLCHAIN',$previousToolchain,'Process')
        }
    } finally { Pop-Location }

    $wheels = @(Get-ChildItem -LiteralPath $wheelDir -Filter '*.whl' -File)
    if ($wheels.Count -ne 1) { throw 'Expected exactly one wheel' }
    $archives = @($sourceZip,$nativeZip,$wheels[0].FullName)
    $digests = foreach ($archive in $archives) {
        if ((Get-Item -LiteralPath $archive).Length -eq 0) { throw "Empty package: $archive" }
        $relative = $archive.Substring($staged.Length+1).Replace('\','/')
        "$((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant())  $relative"
    }
    [IO.File]::WriteAllLines((Join-Path $staged 'SHA256SUMS'),[string[]]$digests)
    # Directory.Move on the same volume fails if another writer created the output.
    [IO.Directory]::Move($staged,$destination)
    Write-Host "Development packages for $Target are in $destination"
} finally { Pop-Location }
