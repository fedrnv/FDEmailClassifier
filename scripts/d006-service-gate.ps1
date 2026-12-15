# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
param(
    [Parameter(Mandatory)][string]$Candidate,
    [Parameter(Mandatory)][string]$Scratch
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath (Join-Path $PSScriptRoot '..')
$root = (Get-Location).Path

function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed with exit code $LASTEXITCODE" }
}

if ($Candidate -cnotmatch '^[0-9a-f]{40}$' -or
    (Invoke-Checked git @('rev-parse', 'HEAD')) -cne $Candidate -or
    (Invoke-Checked git @('status', '--porcelain', '--untracked-files=all'))) {
    throw 'Check out the exact candidate in a clean worktree.'
}
$scratchPath = (Resolve-Path -LiteralPath $Scratch).Path
if (!(Test-Path -LiteralPath $scratchPath -PathType Container) -or
    $scratchPath -eq $root -or $scratchPath.StartsWith("$root$([IO.Path]::DirectorySeparatorChar)", [StringComparison]::OrdinalIgnoreCase) -or
    (Get-ChildItem -LiteralPath $scratchPath -Force)) {
    throw 'Supply an empty, caller-managed scratch directory outside the checkout.'
}
$tree = Invoke-Checked git @('rev-parse', 'HEAD^{tree}')
Write-Output "D006 service candidate $Candidate tree $tree"
Invoke-Checked rustc @('--version')
Invoke-Checked curl.exe @('--version')

foreach ($doc in @('docs/integrations/fdfiles.md', 'examples/http/README.md')) {
    $text = Get-Content -LiteralPath $doc -Raw
    foreach ($match in [regex]::Matches($text, '\]\(([^)#]+)(?:#[^)]*)?\)')) {
        $path = $match.Groups[1].Value
        if ($path -match '^[a-zA-Z][a-zA-Z0-9+.-]*:') { continue }
        $target = Join-Path (Split-Path -Parent $doc) $path
        if (!(Test-Path -LiteralPath $target -PathType Leaf)) { throw "Broken link in $doc to $path" }
    }
}

$api = Get-Content schemas/rest-api-v1.openapi.json -Raw | ConvertFrom-Json
$single = $api.paths.'/v1/classify'.post
$batch = $api.paths.'/v1/classify/batch'.post
$resultSchema = 'classification-v1.schema.json'
$fixture = Get-Content examples/http/synthetic-email.json -Raw | ConvertFrom-Json
$fields = @($fixture.PSObject.Properties.Name | Sort-Object)
$email = $api.components.schemas.Email
if ($api.info.version -cne '1' -or
    $api.components.securitySchemes.BearerAuth.scheme -cne 'bearer' -or
    $single.requestBody.content.'application/json'.schema.'$ref' -cne '#/components/schemas/Email' -or
    $single.responses.'200'.content.'application/json'.schema.'$ref' -cne $resultSchema -or
    $batch.responses.'200'.content.'application/json'.schema.'$ref' -cne '#/components/schemas/BatchResult' -or
    $api.components.schemas.BatchResult.properties.results.items.'$ref' -cne $resultSchema -or
    (Compare-Object @($email.required | Sort-Object) $fields -CaseSensitive) -or
    $fields.Count -ne 3 -or $fixture.format -cnotin $email.properties.format.enum -or
    (Get-Content examples/http/src/main.rs -Raw) -cnotmatch 'http://127\.0\.0\.1:18740/v1/classify"') {
    throw 'The client route, synthetic input or result references disagree with REST v1.'
}
foreach ($document in @('docs/api/rest-api-v1.md', 'docs/integrations/fdfiles.md')) {
    if ((Get-Content -LiteralPath $document -Raw) -notmatch '503\s+classification_unavailable') {
        throw "$document must describe the metadata-only 503 boundary."
    }
}

function Get-LockedRegistryEntries([string]$Path) {
    $entries = (Get-Content -LiteralPath $Path -Raw) -split '(?m)^\[\[package\]\]\r?$'
    foreach ($entry in $entries) {
        if ($entry -notmatch '(?m)^source = "registry\+[^"]+"') { continue }
        if ($entry -notmatch '(?m)^checksum = "[a-f0-9]{64}"') { throw "Missing registry checksum in $Path" }
        ($entry -split '\r?\n' | Where-Object { $_ -match '^(name|version|source|checksum) = ' }) -join '|'
    }
}
$rootEntries = @(Get-LockedRegistryEntries Cargo.lock)
$exampleEntries = @(Get-LockedRegistryEntries examples/http/Cargo.lock)
if (!$exampleEntries.Count -or @($exampleEntries | Where-Object { $_ -cnotin $rootEntries }).Count) {
    throw 'The example uses a registry entry outside the root lock.'
}
Write-Output "PASS: public links, REST v1 adapter contract and $($exampleEntries.Count) locked registry entries."

$previousTarget = $env:CARGO_TARGET_DIR
try {
    $env:CARGO_TARGET_DIR = Join-Path $scratchPath 'target'
    Invoke-Checked cargo @('test', '--locked', '--offline', '-p', 'fdemailclassifier-server', '--', '--test-threads=1')
    Invoke-Checked cargo @('test', '--locked', '--offline', '--manifest-path', 'examples/http/Cargo.toml', '--', '--test-threads=1')
} finally {
    $env:CARGO_TARGET_DIR = $previousTarget
}
if ((Invoke-Checked git @('rev-parse', 'HEAD')) -cne $Candidate -or
    (Invoke-Checked git @('status', '--porcelain', '--untracked-files=all'))) {
    throw 'The candidate changed during the service checks.'
}
Write-Output 'PASS: D006 service and independent public example checks.'
