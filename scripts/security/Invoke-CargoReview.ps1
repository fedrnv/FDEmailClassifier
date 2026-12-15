# SPDX-License-Identifier: Apache-2.0
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$CargoDeny,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{64}$')][string]$CargoDenySha256,
    [Parameter(Mandatory)][string]$AdvisoryDb,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{40}$')][string]$AdvisoryRevision
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath "$PSScriptRoot/../..").Path
$tool = (Get-Item -LiteralPath $CargoDeny).FullName
if ((Get-FileHash -LiteralPath $tool -Algorithm SHA256).Hash -ine $CargoDenySha256) {
    throw 'cargo-deny executable checksum mismatch'
}
$version = & $tool deny --version
if ($LASTEXITCODE -ne 0 -or $version -cne 'cargo-deny 0.22.3') { throw 'Expected cargo-deny 0.22.3' }
$db = Get-Item -LiteralPath $AdvisoryDb
if (!$db.PSIsContainer -or $db.Name -cne 'advisory-db-3157b0e258782691') {
    throw 'Pass the advisory-db-3157b0e258782691 checkout used by cargo-deny 0.22.3'
}
$previousGitReplace = $env:GIT_NO_REPLACE_OBJECTS
$env:GIT_NO_REPLACE_OBJECTS = '1'
try {
    $dbRoot = & git -C $db.FullName rev-parse --show-toplevel
    if ($LASTEXITCODE -ne 0 -or [IO.Path]::GetFullPath($dbRoot) -ne $db.FullName) {
        throw 'Advisory database must be a Git checkout root'
    }
    $actual = & git -C $db.FullName rev-parse HEAD
    if ($LASTEXITCODE -ne 0 -or $actual -cne $AdvisoryRevision) { throw 'RustSec snapshot revision mismatch' }
    $dirty = & git -C $db.FullName status --porcelain --untracked-files=all --ignored=matching
    if ($LASTEXITCODE -ne 0 -or $dirty) { throw 'RustSec snapshot must be clean' }
} finally { $env:GIT_NO_REPLACE_OBJECTS = $previousGitReplace }

$rust = & cargo +1.98.0 --version
if ($LASTEXITCODE -ne 0 -or $rust -notmatch '^cargo 1\.98\.0 ') { throw 'Expected Cargo 1.98.0' }
$policy = Join-Path $root 'deny.toml'
$parent = $db.Parent.FullName.Replace('\', '/')
# Reject characters that would change the TOML value or expand to a different directory.
if ($parent -match '[\x00-\x1f$"~]') { throw 'Unsupported characters in advisory database parent path' }
$checkSettings = @"

[advisories]
db-urls = ["https://github.com/RustSec/advisory-db"]
db-path = "$parent"
yanked = "deny"
unsound = "all"
unmaintained = "all"
"@
$config = [IO.Path]::GetTempFileName()
Push-Location -LiteralPath $root
try {
    $env:GIT_NO_REPLACE_OBJECTS = '1'
    $scanCargo = & cargo --version
    if ($LASTEXITCODE -ne 0 -or $scanCargo -cne $rust) { throw 'Active Cargo differs from the pinned 1.98.0 toolchain' }
    [IO.File]::WriteAllText($config, [IO.File]::ReadAllText($policy) + "`n" + $checkSettings + "`n")
    $failed = [Collections.Generic.List[string]]::new()
    $manifests = @('Cargo.toml', 'bindings/python/Cargo.toml', 'examples/http/Cargo.toml')
    Write-Output "RustSec $actual, $rust, $version, deny.toml SHA-256 $((Get-FileHash -LiteralPath $policy -Algorithm SHA256).Hash)"
    foreach ($manifest in $manifests) {
        $lock = $manifest -replace '\.toml\z', '.lock'
        $before = (Get-FileHash -LiteralPath $lock -Algorithm SHA256).Hash
        foreach ($scope in @('default', 'all-features')) {
            $features = @()
            if ($scope -eq 'all-features') { $features = @('--all-features') }
            Write-Output "Checking $manifest ($scope), $lock SHA-256 $before"
            # Windows PowerShell wraps redirected native stderr as ErrorRecords.
            # Let the scanner finish and use its actual exit code for the gate.
            $ErrorActionPreference = 'Continue'
            try {
                & $tool deny --frozen --color never --manifest-path $manifest --config $config @features check advisories bans licenses sources
                $scanExit = $LASTEXITCODE
            } finally { $ErrorActionPreference = 'Stop' }
            if ($scanExit -ne 0) { $failed.Add("$manifest ($scope)") }
        }
        if ((Get-FileHash -LiteralPath $lock -Algorithm SHA256).Hash -cne $before) { throw "Cargo lockfile changed: $lock" }
    }
    if ($failed.Count -gt 0) { throw "Cargo supply-chain review blocked for $($failed -join ', '). Review the scanner diagnostics." }
} finally {
    $env:GIT_NO_REPLACE_OBJECTS = $previousGitReplace
    Pop-Location
    Remove-Item -LiteralPath $config -ErrorAction Stop
}
