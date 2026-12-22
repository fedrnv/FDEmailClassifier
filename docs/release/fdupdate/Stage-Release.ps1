# SPDX-License-Identifier: Apache-2.0
param(
    [Parameter(Mandatory)][string]$Workspace,
    [Parameter(Mandatory)][string]$Inbox,
    [Parameter(Mandatory)][string]$Publisher,
    [Parameter(Mandatory)][string]$Verifier,
    [Parameter(Mandatory)][string]$TrustedPublicKey,
    [Parameter(Mandatory)][string]$SignedManifest,
    [Parameter(Mandatory)][string]$DetachedSignature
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

function Assert-PinnedFile([string]$Path, [string]$Digest, [long]$Maximum, [string]$Label) {
    $file = Get-RegularFile $Path
    if ($Digest -cnotmatch '\A[0-9a-f]{64}\z' -or
        $file.Length -eq 0 -or $file.Length -gt $Maximum -or (Get-Digest $file.FullName) -cne $Digest) {
        throw "$Label does not match protected approval."
    }
    $file.FullName
}

function Test-EvidenceId([object]$Value) {
    $Value -is [string] -and $Value -cmatch '\Asha256:[0-9a-f]{64}\z'
}

function Test-Identifier([object]$Value) {
    $Value -is [string] -and $Value -cmatch '\A[a-z0-9](?:[a-z0-9._-]{0,126}[a-z0-9])?\z'
}

function Assert-Keys($Value, [string[]]$Keys) {
    if ($Value -isnot [pscustomobject]) { throw 'Expected a release manifest object.' }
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

$manifestRelative = if ($env:FDUPDATE_TARGET -ceq 'model') {
    'docs/release/fdupdate/model-release-manifest.json'
} else {
    'docs/release/fdupdate/release-manifest.json'
}
$manifestPath = Join-Path $Workspace $manifestRelative
$manifestFile = Get-RegularFile $manifestPath
if ($manifestFile.Length -gt 16384 -or $env:FDUPDATE_APPROVED_MANIFEST_SHA256 -cnotmatch '^[0-9a-f]{64}$' -or
    (Get-Digest $manifestPath) -cne $env:FDUPDATE_APPROVED_MANIFEST_SHA256) {
    throw 'The exact protected release manifest approval is required.'
}
Assert-CommittedFile $manifestRelative $manifestPath
$manifest = Get-Content -LiteralPath $manifestPath -Encoding UTF8 -Raw | ConvertFrom-Json
Assert-Keys $manifest @('schema', 'version', 'target', 'package_source', 'bytes', 'sha256', 'd007', 'd008',
    'operator', 'code_license', 'model', 'publication')
if ($manifest.schema -cne 'fdec-fdupdate-manifest/v2' -or
    $manifest.target -isnot [string] -or
    $manifest.target -cne $env:FDUPDATE_TARGET -or
    $manifest.version -isnot [string] -or $manifest.version -cne $env:RELEASE_VERSION -or
    $manifest.package_source -isnot [string] -or $manifest.package_source -cnotmatch '\A[0-9a-f]{40}\z' -or
    $manifest.sha256 -isnot [string] -or $manifest.sha256 -cnotmatch '\A[0-9a-f]{64}\z' -or
    ( -not (Test-EvidenceId $manifest.d007)) -or ( -not (Test-EvidenceId $manifest.d008)) -or
    ( -not (Test-EvidenceId $manifest.operator))) {
    throw 'Required release identity or gate evidence is missing.'
}
if (($manifest.bytes -isnot [int] -and $manifest.bytes -isnot [long]) -or
    $manifest.bytes -le 0 -or $manifest.bytes -gt $cap) {
    throw 'The declared artifact exceeds the FDUpdate size boundary or has an invalid length.'
}

$publication = $manifest.publication
Assert-Keys $publication @('origin', 'project_key', 'key_id', 'product', 'component', 'platform', 'architecture',
    'artifact', 'comment')
$origin = $null
if ($publication.origin -isnot [string] -or $publication.origin -cne $env:FDUPDATE_ORIGIN -or
    $publication.origin -cnotmatch '\Ahttps://[^/\s\\%?#@]+/?\z' -or
    -not [Uri]::TryCreate($publication.origin, [UriKind]::Absolute, [ref]$origin) -or $origin.Port -eq 0 -or
    -not (Test-Identifier $publication.project_key) -or $publication.project_key -cne $env:FDUPDATE_PROJECT_KEY -or
    $publication.key_id -isnot [string] -or $publication.key_id -cnotmatch '\A[A-Za-z0-9][A-Za-z0-9._-]{0,127}\z' -or
    $publication.key_id -cne $env:FDUPDATE_KEY_ID -or
    -not (Test-Identifier $publication.product) -or -not (Test-Identifier $publication.component) -or
    $publication.platform -isnot [string] -or $publication.platform -cnotin @('linux', 'windows') -or
    -not (Test-Identifier $publication.architecture) -or
    $publication.artifact -isnot [string] -or $publication.artifact -cnotmatch '\A[A-Za-z0-9][A-Za-z0-9._-]{0,127}\z' -or
    $publication.comment -isnot [string] -or $publication.comment -cnotmatch '\A[ -~]{1,1024}\z' -or
    $publication.comment -cne $env:PUBLICATION_COMMENT) {
    throw 'Approved FDUpdate destination, target and public comment are required.'
}
if ($manifest.target -ceq 'model') {
    if ($null -eq $manifest.model -or $null -ne $manifest.code_license) {
        throw 'Separate exact model admission and redistribution rights are required.'
    }
    Assert-Keys $manifest.model @('admission', 'rights')
    if ((-not (Test-EvidenceId $manifest.model.admission)) -or (-not (Test-EvidenceId $manifest.model.rights)) -or
        $manifest.model.admission -ceq $manifest.model.rights -or
        $manifest.sha256 -cne $env:FDUPDATE_APPROVED_MODEL_SHA256) {
        throw 'Separate exact model admission and redistribution rights are required.'
    }
} elseif ($manifest.target -cin @('sdk', 'cli', 'server')) {
    if ($null -ne $manifest.model -or -not (Test-EvidenceId $manifest.code_license)) {
        throw 'Cleared code requires license evidence and a null model field.'
    }
} else {
    throw 'Unknown FDUpdate target.'
}

$name = $publication.artifact
if ($name -iin @('publications.json', 'fdupdate-publish.py')) {
    throw 'The approved artifact filename conflicts with the publisher handoff.'
}
if ($publication.architecture -cnotin @('x86_64', 'aarch64')) {
    throw 'Unsupported FDUpdate architecture for signed staging.'
}
$platformSuffix = @{ linux = 'unknown-linux-gnu'; windows = 'pc-windows-msvc' }
$platform = "$($publication.architecture)-$($platformSuffix[$publication.platform])"
if ($platform -cne $env:FDUPDATE_SIGNED_PLATFORM -or
    $env:FDUPDATE_SIGNED_ABI -cnotmatch '\A[a-z0-9-]+/[1-9][0-9]*\z' -or
    $env:FDUPDATE_SIGNED_MODEL_FORMAT -cnotmatch '\A[a-z0-9-]+/[1-9][0-9]*\z') {
    throw 'The protected signed compatibility must match the FDUpdate target.'
}
$verifierPath = Assert-PinnedFile $Verifier $env:FDUPDATE_VERIFIER_SHA256 67108864 'Verifier'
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

    $signedInputs = Join-Path $stage '.signature-inputs'
    New-Item -ItemType Directory -Path $signedInputs | Out-Null
    $manifestCopy = Join-Path $signedInputs 'artifact-manifest.json'
    $signatureCopy = Join-Path $signedInputs 'artifact-manifest.sig'
    $keyCopy = Join-Path $signedInputs 'public-key.bin'
    $signedManifestPath = Assert-PinnedFile $SignedManifest $env:FDUPDATE_SIGNED_MANIFEST_SHA256 1048576 'Signed manifest'
    $signaturePath = Assert-PinnedFile $DetachedSignature $env:FDUPDATE_SIGNATURE_SHA256 64 'Detached signature'
    $keyPath = Assert-PinnedFile $TrustedPublicKey $env:FDUPDATE_PUBLIC_KEY_SHA256 32 'Trusted public key'
    [IO.File]::Copy($signedManifestPath, $manifestCopy)
    [IO.File]::Copy($signaturePath, $signatureCopy)
    [IO.File]::Copy($keyPath, $keyCopy)
    $null = Assert-PinnedFile $manifestCopy $env:FDUPDATE_SIGNED_MANIFEST_SHA256 1048576 'Staged signed manifest'
    $null = Assert-PinnedFile $signatureCopy $env:FDUPDATE_SIGNATURE_SHA256 64 'Staged detached signature'
    $null = Assert-PinnedFile $keyCopy $env:FDUPDATE_PUBLIC_KEY_SHA256 32 'Staged trusted public key'

    & $verifierPath verify $manifestCopy $stage $keyCopy $signatureCopy $platform `
        $env:FDUPDATE_SIGNED_ABI $env:FDUPDATE_SIGNED_MODEL_FORMAT
    if ($LASTEXITCODE -ne 0) { throw 'FDEC-051 verification failed for the staged artifact.' }

    $signed = Get-Content -LiteralPath $manifestCopy -Encoding UTF8 -Raw | ConvertFrom-Json
    $artifacts = @($signed.artifacts)
    if ($artifacts.Count -ne 1 -or $signed.version -cne $manifest.version -or
        $signed.provenance.source_commit -cne $manifest.package_source) {
        throw 'Signed release version, source and single artifact must match approval.'
    }
    $artifact = $artifacts[0]
    $kind = @{ sdk = 'sdk'; cli = 'binary'; server = 'binary'; model = 'model' }
    $license = if ($manifest.target -ceq 'model') { $manifest.model.rights } else { $manifest.code_license }
    if ($artifact.name -cne $name -or $artifact.kind -cne $kind[$manifest.target] -or
        $artifact.bytes -ne $manifest.bytes -or $artifact.sha256 -cne $manifest.sha256 -or
        $artifact.license_evidence_sha256 -cne $license.Substring(7)) {
        throw 'Signed artifact identity and license evidence must match approval.'
    }
    if ($manifest.target -ceq 'model' -and $artifact.model_admission_sha256 -cne $manifest.model.admission.Substring(7)) {
        throw 'Signed model admission must match approval.'
    }
    Remove-Item -LiteralPath $manifestCopy, $signatureCopy, $keyCopy, $signedInputs -Force

    $publisherCopy = Join-Path $stage 'fdupdate-publish.py'
    [IO.File]::Copy($Publisher, $publisherCopy)
    if ((Get-Digest $publisherCopy) -cne $publisherDigest) {
        throw 'Staged canonical FDUpdate publisher digest mismatch.'
    }
    # The upstream helper hashes this legacy recipe name inside its workspace.
    $recipeDir = Join-Path $stage '.github/workflows'
    New-Item -ItemType Directory -Path $recipeDir | Out-Null
    $recipeCopy = Join-Path $recipeDir 'fdupdate-release.yml'
    [IO.File]::Copy($recipe, $recipeCopy)
    Assert-CommittedFile '.github/workflows/publish.yml' $recipeCopy

    $target = [ordered]@{
        product = $publication.product
        component = $publication.component
        platform = $publication.platform
        architecture = $publication.architecture
        artifact = $name
    }
    $json = ConvertTo-Json -InputObject @($target) -Compress
    [IO.File]::WriteAllText((Join-Path $stage 'publications.json'), $json + [char]10, [Text.UTF8Encoding]::new($false))
} catch {
    Remove-Item -LiteralPath $stage -Recurse -Force
    throw
}
