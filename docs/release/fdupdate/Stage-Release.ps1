# SPDX-License-Identifier: Apache-2.0
param(
    [Parameter(Mandatory)][string]$Workspace,
    [Parameter(Mandatory)][string]$Inbox,
    [Parameter(Mandatory)][string]$Publisher
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$cap = 536870912
$workflow = 'fedrnv/FDEmailClassifier/.github/workflows/publish.yml@refs/heads/main'
if ($env:GITHUB_EVENT_NAME -cne 'workflow_dispatch' -or
    $env:GITHUB_REPOSITORY -cne 'fedrnv/FDEmailClassifier' -or
    $env:GITHUB_REF -cne 'refs/heads/main' -or $env:GITHUB_WORKFLOW_REF -cne $workflow -or
    $env:GITHUB_SHA -cnotmatch '^[0-9a-f]{40}$' -or
    $env:GITHUB_SHA -cne $env:FDUPDATE_APPROVED_SHA) {
    throw 'The manual workflow ref and approved source revision are required.'
}

$head = git -C $Workspace rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $head -cne $env:GITHUB_SHA) {
    throw 'The checkout must match the approved workflow revision.'
}

function Get-RegularFile([string]$Path) {
    $file = Get-Item -LiteralPath $Path -Force
    if ($file -isnot [IO.FileInfo] -or $file.Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) {
        throw 'A regular non-link file is required.'
    }
    $file
}

function Get-Digest([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Test-EvidenceId([object]$Value) {
    $Value -is [string] -and $Value -cmatch '^sha256:[0-9a-f]{64}$'
}

function Assert-Keys($Value, [string[]]$Keys) {
    $actual = @($Value.PSObject.Properties.Name)
    if (@(Compare-Object $actual $Keys -CaseSensitive).Count -ne 0) {
        throw 'Unexpected release manifest fields.'
    }
}

function Assert-CommittedFile([string]$Relative, [string]$Path) {
    $committedBlob = git -C $Workspace ls-tree --object-only HEAD -- $Relative
    if ($LASTEXITCODE -ne 0 -or !$committedBlob) {
        throw 'The workflow and release manifest must be committed at the approved revision.'
    }
    $workingBlob = git -C $Workspace hash-object --no-filters -- $Path
    if ($LASTEXITCODE -ne 0 -or $workingBlob -cne $committedBlob) {
        throw 'The workflow and release manifest must match the committed bytes.'
    }
}

$manifestRelative = 'docs/release/fdupdate/release-manifest.json'
$manifestPath = Join-Path $Workspace $manifestRelative
$manifestFile = Get-RegularFile $manifestPath
if ($manifestFile.Length -gt 16384 -or $env:FDUPDATE_APPROVED_MANIFEST_SHA256 -cnotmatch '^[0-9a-f]{64}$' -or
    (Get-Digest $manifestPath) -cne $env:FDUPDATE_APPROVED_MANIFEST_SHA256) {
    throw 'The exact protected release manifest approval is required.'
}
Assert-CommittedFile $manifestRelative $manifestPath
$manifest = Get-Content -LiteralPath $manifestPath -Encoding UTF8 -Raw | ConvertFrom-Json
Assert-Keys $manifest @('schema', 'version', 'target', 'package_source', 'bytes', 'sha256', 'd007', 'd008', 'operator', 'model')
if ($manifest.schema -cne 'fdec-fdupdate-manifest/v1' -or
    $manifest.target -cne $env:FDUPDATE_TARGET -or
    $manifest.version -isnot [string] -or $manifest.version -cne $env:RELEASE_VERSION -or
    $manifest.package_source -cnotmatch '^[0-9a-f]{40}$' -or
    $manifest.sha256 -cnotmatch '^[0-9a-f]{64}$' -or
    ( -not (Test-EvidenceId $manifest.d007)) -or ( -not (Test-EvidenceId $manifest.d008)) -or
    ( -not (Test-EvidenceId $manifest.operator))) {
    throw 'Required release identity or gate evidence is missing.'
}
if (($manifest.bytes -isnot [int] -and $manifest.bytes -isnot [long]) -or
    $manifest.bytes -le 0 -or $manifest.bytes -gt $cap) {
    throw 'The declared artifact exceeds the FDUpdate size boundary or has an invalid length.'
}

switch -CaseSensitive ($manifest.target) {
    'sdk' {
        if ($null -ne $manifest.model) { throw 'SDK manifest requires a null model field.' }
        $component = 'rust-sdk-source'
        $name = 'fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz'
    }
    'model' {
        Assert-Keys $manifest.model @('admission', 'rights')
        if (( -not (Test-EvidenceId $manifest.model.admission)) -or ( -not (Test-EvidenceId $manifest.model.rights)) -or
            $manifest.model.admission -ceq $manifest.model.rights -or
            $manifest.sha256 -cne $env:FDUPDATE_APPROVED_MODEL_SHA256) {
            throw 'Separate exact model admission and redistribution rights are required.'
        }
        $component = 'model'
        $name = 'fdemailclassifier-model-linux-x86_64.tar.xz'
    }
    default { throw 'Unknown FDUpdate target.' }
}

$inboxEntry = Get-Item -LiteralPath $Inbox -Force
if ($inboxEntry -isnot [IO.DirectoryInfo] -or $inboxEntry.Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) {
    throw 'A trusted, prepositioned non-link inbox is required.'
}
$inputPath = Join-Path $Inbox $name
$inputFile = Get-RegularFile $inputPath
if ($inputFile.Length -ne $manifest.bytes) { throw 'Artifact size differs from the approval.' }

$publisherFile = Get-RegularFile $Publisher
$publisherDigest = 'b6d85b77dbd4292e8b3e3ccbf184b133426d0e3c7a7af07385dd2f46a09b4c08'
if ($publisherFile.Length -gt 65536 -or (Get-Digest $Publisher) -cne $publisherDigest) {
    throw 'Canonical FDUpdate publisher digest mismatch.'
}

$recipe = Join-Path $Workspace '.github/workflows/publish.yml'
$null = Get-RegularFile $recipe
Assert-CommittedFile '.github/workflows/publish.yml' $recipe
$stage = Join-Path $Workspace '.fdupdate-stage'
New-Item -ItemType Directory -Path $stage | Out-Null
try {
    $output = Join-Path $stage $name
    [IO.File]::Copy($inputPath, $output)
    if ((Get-RegularFile $output).Length -ne $manifest.bytes -or (Get-Digest $output) -cne $manifest.sha256) {
        throw 'Staged artifact integrity differs from the approval.'
    }

    $publisherCopy = Join-Path $stage 'fdupdate-publish.py'
    [IO.File]::Copy($Publisher, $publisherCopy)
    if ((Get-Digest $publisherCopy) -cne $publisherDigest) {
        throw 'Staged canonical FDUpdate publisher digest mismatch.'
    }
    # The upstream helper hashes this legacy recipe name inside its workspace.
    $recipeDir = Join-Path $stage '.github/workflows'
    New-Item -ItemType Directory -Path $recipeDir | Out-Null
    [IO.File]::Copy($recipe, (Join-Path $recipeDir 'fdupdate-release.yml'))

    $target = [ordered]@{
        product = 'fdemailclassifier'
        component = $component
        platform = 'linux'
        architecture = 'x86_64'
        artifact = $name
    }
    $json = ConvertTo-Json -InputObject @($target) -Compress
    [IO.File]::WriteAllText((Join-Path $stage 'publications.json'), $json + [char]10, [Text.UTF8Encoding]::new($false))
} catch {
    Remove-Item -LiteralPath $stage -Recurse -Force
    throw
}
