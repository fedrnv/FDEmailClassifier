param([string]$Root = (Resolve-Path "$PSScriptRoot/../..").Path)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $Root
try {
    $compiler = (Get-Command clang -ErrorAction Stop).Source
    & cargo run --locked -p fdemailclassifier-ffi --bin generate-header -- --check
    if ($LASTEXITCODE -ne 0) { throw 'Generated header validation failed' }
    & cargo build --locked -p fdemailclassifier-ffi --lib --features synthetic-fixtures
    if ($LASTEXITCODE -ne 0) { throw 'Fixture library build failed' }
    $targetRoot = if ($env:CARGO_TARGET_DIR) { [IO.Path]::GetFullPath($env:CARGO_TARGET_DIR) } else { Join-Path $Root 'target' }
    $debug = Join-Path $targetRoot 'debug'
    $fixtureExe = Join-Path $debug 'fdec-c-fixture.exe'
    $defaultExe = Join-Path $debug 'fdec-c-default.exe'
    $importLibrary = Join-Path $debug 'fdemailclassifier_ffi.dll.lib'
    & $compiler -std=c11 -Wall -Wextra -Werror -DFDEC_ENABLE_SYNTHETIC_FIXTURES -I include examples/c/smoke.c $importLibrary -o $fixtureExe
    if ($LASTEXITCODE -ne 0) { throw 'Fixture C consumer compilation failed' }
    & $fixtureExe
    if ($LASTEXITCODE -ne 0) { throw 'Fixture C consumer failed' }
    # Separate process: runtime reservations are released asynchronously on drop.
    & $fixtureExe --cancel
    if ($LASTEXITCODE -ne 0) { throw 'Fixture C cancellation consumer failed' }
    & $fixtureExe --quota
    if ($LASTEXITCODE -ne 0) { throw 'Fixture C quota consumer failed' }
    & cargo build --locked -p fdemailclassifier-ffi --lib --no-default-features
    if ($LASTEXITCODE -ne 0) { throw 'Default library build failed' }
    & $compiler -std=c11 -Wall -Wextra -Werror -I include examples/c/smoke.c $importLibrary -o $defaultExe
    if ($LASTEXITCODE -ne 0) { throw 'Default C consumer compilation failed' }
    & $defaultExe
    if ($LASTEXITCODE -ne 0) { throw 'Default C consumer failed' }
} finally {
    Pop-Location
}
