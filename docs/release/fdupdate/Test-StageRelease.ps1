# SPDX-License-Identifier: Apache-2.0
param(
    [Parameter(Mandatory)][string]$CanonicalPublisher,
    [Parameter(Mandatory)][string]$Verifier,
    [string]$Python = 'python'
)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/Get-ReleaseInputs.ps1"
Add-Type -AssemblyName System.IO.Compression.FileSystem
$root = Join-Path ([IO.Path]::GetTempPath()) ("fdec-release-test-" + [guid]::NewGuid())
$workspace = Join-Path $root 'repository'
$inbox = Join-Path $root 'inbox'
$manifestDir = Join-Path $workspace 'docs/release/fdupdate'
$publisherInput = (Resolve-Path -LiteralPath $CanonicalPublisher).Path
$verifierInput = (Resolve-Path -LiteralPath $Verifier).Path
$key = Join-Path $root 'public-key.bin'
$seed = Join-Path $root 'seed.bin'
$signedManifest = Join-Path $root 'artifact-manifest.json'
$signature = Join-Path $root 'artifact-manifest.sig'
$platform = 'x86_64-unknown-linux-gnu'
$abi = 'fdec-c-abi/1'
$modelFormat = 'gguf/3'
$stage = Join-Path $workspace '.fdupdate-stage'
$sdkName = 'fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz'
$modelName = 'fdemailclassifier-model-linux-x86_64.tar.xz'
$gate = 'sha256:' + ('a' * 64)
$self = Join-Path $PSScriptRoot 'Stage-Release.ps1'
$wireTest = Join-Path $PSScriptRoot '../../../scripts/fdupdate/test_publication.py'
$codeComment = 'Free of charge. Commercial use allowed under applicable license terms. Synthetic release.'
$workflowTemplate = Get-Content -Raw (Join-Path $PSScriptRoot 'fdupdate-release.yml')
$testEnv = @('GITHUB_EVENT_NAME', 'GITHUB_REPOSITORY', 'GITHUB_REF', 'GITHUB_WORKFLOW_REF',
    'GITHUB_SHA', 'FDUPDATE_APPROVED_SHA', 'FDUPDATE_APPROVED_MODEL_SHA256', 'FDUPDATE_TARGET',
    'RELEASE_VERSION', 'FDUPDATE_APPROVED_MANIFEST_SHA256', 'PUBLICATION_COMMENT',
    'FDUPDATE_ORIGIN', 'FDUPDATE_PROJECT_KEY', 'FDUPDATE_KEY_ID',
    'FDUPDATE_VERIFIER_SHA256', 'FDUPDATE_PUBLIC_KEY_SHA256', 'FDUPDATE_SIGNED_MANIFEST_SHA256',
    'FDUPDATE_SIGNATURE_SHA256', 'FDUPDATE_SIGNED_PLATFORM', 'FDUPDATE_SIGNED_ABI', 'FDUPDATE_SIGNED_MODEL_FORMAT')
$saved = @{}
foreach ($name in $testEnv) { $saved[$name] = [Environment]::GetEnvironmentVariable($name) }

function Write-Manifest([switch]$Uncommitted) {
    $name = if ($manifest.target -ceq 'model') { 'model-release-manifest.json' } else { 'release-manifest.json' }
    $script:manifestPath = Join-Path $manifestDir $name
    [IO.File]::WriteAllText($manifestPath, ($manifest | ConvertTo-Json -Depth 4))
    $env:FDUPDATE_APPROVED_MANIFEST_SHA256 = (Get-FileHash $manifestPath).Hash.ToLowerInvariant()
    if (!$Uncommitted) {
        git -C $workspace add -- "docs/release/fdupdate/$name"
        if ($LASTEXITCODE) { throw 'Fixture git add failed.' }
        git -C $workspace -c user.name=Fixture -c user.email=fixture@example.invalid commit -q --allow-empty -m manifest
        if ($LASTEXITCODE) { throw 'Fixture commit failed.' }
        $env:GITHUB_SHA = git -C $workspace rev-parse HEAD
        $env:FDUPDATE_APPROVED_SHA = $env:GITHUB_SHA
    }
}

function Get-Digest([string]$Path) {
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Write-HexFixture([string]$Path, [string]$Hex) {
    [byte[]]$bytes = for ($offset = 0; $offset -lt $Hex.Length; $offset += 2) {
        [Convert]::ToByte($Hex.Substring($offset, 2), 16)
    }
    [IO.File]::WriteAllBytes($Path, $bytes)
}

function Write-SignedFixture([hashtable]$ReleaseChanges = @{}, [hashtable]$ArtifactChanges = @{}) {
    $kind = @{ sdk = 'sdk'; cli = 'binary'; server = 'binary'; model = 'model' }
    $name = $manifest.publication.artifact
    $license = if ($manifest.target -ceq 'model') { $manifest.model.rights } else { $manifest.code_license }
    $artifact = @{
        name = $name; kind = $kind[$manifest.target]; bytes = $manifest.bytes; sha256 = $manifest.sha256
        url = "https://example.com/releases/$name"; license_evidence_sha256 = $license.Substring(7)
    }
    if ($manifest.target -ceq 'model') {
        $artifact.model_admission_sha256 = $manifest.model.admission.Substring(7)
    }
    foreach ($field in $ArtifactChanges.Keys) { $artifact[$field] = $ArtifactChanges[$field] }
    $payload = @{
        schema = 'fdec-artifact-manifest/v1'; version = $manifest.version; platform = $platform
        abi = $abi; model_format = $modelFormat
        provenance = @{ source_commit = $manifest.package_source; build_recipe_sha256 = ('2' * 64) }
        artifacts = @($artifact)
    }
    foreach ($field in $ReleaseChanges.Keys) { $payload[$field] = $ReleaseChanges[$field] }
    [IO.File]::WriteAllText($signedManifest, ($payload | ConvertTo-Json -Depth 6))
    if (Test-Path -LiteralPath $signature) { Remove-Item -LiteralPath $signature }
    & $verifierInput sign $signedManifest $inbox $seed $signature $platform $abi $modelFormat
    if ($LASTEXITCODE) { throw 'Synthetic FDEC-051 signing failed.' }
    $env:FDUPDATE_SIGNED_MANIFEST_SHA256 = Get-Digest $signedManifest
    $env:FDUPDATE_SIGNATURE_SHA256 = Get-Digest $signature
}

function Invoke-Stage {
    $arguments = @{
        Workspace = $workspace; Inbox = $inbox; Publisher = $publisherInput; Verifier = $verifierInput
        TrustedPublicKey = $key; SignedManifest = $signedManifest; DetachedSignature = $signature
    }
    & $self @arguments
}

function Reject([string]$Message) {
    $caught = $null
    try { Invoke-Stage }
    catch { $caught = $_ }
    if ($null -eq $caught -or $caught.Exception.Message -notlike "*$Message*" -or (Test-Path $stage)) {
        throw "Expected failure with no staged output: $Message. Actual: $caught"
    }
}

function Test-Publication {
    & $Python -I -S -B $wireTest $stage $manifestPath
    if ($LASTEXITCODE) { throw 'Synthetic FDUpdate transport check failed.' }
}

try {
    New-Item -ItemType Directory -Path $manifestDir, $inbox | Out-Null
    # Public Ed25519 test vector, never an operator key.
    Write-HexFixture $seed '9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60'
    Write-HexFixture $key 'd75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a'
    $env:FDUPDATE_VERIFIER_SHA256 = Get-Digest $verifierInput
    $env:FDUPDATE_PUBLIC_KEY_SHA256 = Get-Digest $key
    $env:FDUPDATE_SIGNED_PLATFORM = $platform
    $env:FDUPDATE_SIGNED_ABI = $abi
    $env:FDUPDATE_SIGNED_MODEL_FORMAT = $modelFormat
    $recipeDir = Join-Path $workspace '.github/workflows'
    New-Item -ItemType Directory -Path $recipeDir | Out-Null
    [IO.File]::WriteAllText((Join-Path $recipeDir 'publish.yml'), $workflowTemplate.Replace("`r`n", "`n"))
    git -C $workspace init -q
    if ($LASTEXITCODE) { throw 'Fixture git init failed.' }
    git -C $workspace config core.autocrlf false
    git -C $workspace add -- .github/workflows/publish.yml
    git -C $workspace -c user.name=Fixture -c user.email=fixture@example.invalid commit -q -m fixture
    if ($LASTEXITCODE) { throw 'Fixture commit failed.' }

    $env:GITHUB_EVENT_NAME = 'workflow_dispatch'
    $env:GITHUB_REPOSITORY = 'fedrnv/FDEmailClassifier'
    $env:GITHUB_REF = 'refs/heads/main'
    $env:GITHUB_WORKFLOW_REF = 'fedrnv/FDEmailClassifier/.github/workflows/publish.yml@refs/heads/main'
    $env:GITHUB_SHA = git -C $workspace rev-parse HEAD
    $env:FDUPDATE_APPROVED_SHA = $env:GITHUB_SHA
    $env:FDUPDATE_APPROVED_MODEL_SHA256 = ''
    $env:RELEASE_VERSION = '0.0.0-fixture'
    $env:FDUPDATE_TARGET = 'sdk'
    $env:FDUPDATE_ORIGIN = 'https://updates.example.invalid'
    $env:FDUPDATE_PROJECT_KEY = 'fixture-public-channel'
    $env:FDUPDATE_KEY_ID = 'fixture-key'
    $env:PUBLICATION_COMMENT = $codeComment
    $sdkPath = Join-Path $inbox $sdkName
    [IO.File]::WriteAllText($sdkPath, 'sdk')
    $digest = (Get-FileHash $sdkPath).Hash.ToLowerInvariant()
    $manifest = [ordered]@{
        schema = 'fdec-fdupdate-manifest/v2'; version = $env:RELEASE_VERSION; target = 'sdk'
        package_source = $env:GITHUB_SHA; bytes = 3; sha256 = $digest
        d007 = $gate; d008 = $gate; operator = $gate; code_license = $gate; model = $null
        publication = [ordered]@{
            origin = $env:FDUPDATE_ORIGIN; project_key = $env:FDUPDATE_PROJECT_KEY; key_id = $env:FDUPDATE_KEY_ID
            product = 'fixture-product'; component = 'fixture-sdk'; platform = 'linux'; architecture = 'x86_64'
            artifact = $sdkName; comment = $codeComment
        }
    }

    Write-SignedFixture
    Write-Manifest -Uncommitted
    Reject 'must be committed'
    Write-Manifest
    $manifest.version = '0.0.0-dirty'
    Write-Manifest -Uncommitted
    Reject 'must match the committed bytes'
    $manifest.version = $env:RELEASE_VERSION
    Write-Manifest

    $realPublisher = $publisherInput
    $publisherInput = Join-Path $root 'modified-publisher.py'
    [IO.File]::WriteAllText($publisherInput, 'modified')
    Reject 'publisher digest mismatch'
    $publisherInput = $realPublisher
    $recipePath = Join-Path $recipeDir 'publish.yml'
    [IO.File]::AppendAllText($recipePath, '# dirty')
    Reject 'must match the committed bytes'
    [IO.File]::WriteAllText($recipePath, $workflowTemplate.Replace("`r`n", "`n"))
    $verifierPin = $env:FDUPDATE_VERIFIER_SHA256
    $env:FDUPDATE_VERIFIER_SHA256 = ''
    Reject 'Verifier does not match protected approval'
    $env:FDUPDATE_VERIFIER_SHA256 = $verifierPin
    $env:FDUPDATE_SIGNED_PLATFORM = 'x86_64-pc-windows-msvc'
    Reject 'protected signed compatibility'
    $env:FDUPDATE_SIGNED_PLATFORM = $platform
    $env:FDUPDATE_SIGNED_ABI = 'fdec-c-abi/2'
    Reject 'FDEC-051 verification failed'
    $env:FDUPDATE_SIGNED_ABI = $abi

    [IO.File]::AppendAllText($signedManifest, ' ')
    Reject 'Signed manifest does not match protected approval'
    $env:FDUPDATE_SIGNED_MANIFEST_SHA256 = Get-Digest $signedManifest
    Reject 'FDEC-051 verification failed'
    Write-SignedFixture

    $originalSignature = [IO.File]::ReadAllBytes($signature)
    $tampered = [byte[]]$originalSignature.Clone()
    $tampered[0] = $tampered[0] -bxor 1
    [IO.File]::WriteAllBytes($signature, $tampered)
    Reject 'Detached signature does not match protected approval'
    $env:FDUPDATE_SIGNATURE_SHA256 = Get-Digest $signature
    Reject 'FDEC-051 verification failed'
    [IO.File]::WriteAllBytes($signature, $originalSignature)
    $env:FDUPDATE_SIGNATURE_SHA256 = Get-Digest $signature

    $originalKey = [IO.File]::ReadAllBytes($key)
    Write-HexFixture $key '3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c'
    Reject 'Trusted public key does not match protected approval'
    $env:FDUPDATE_PUBLIC_KEY_SHA256 = Get-Digest $key
    Reject 'FDEC-051 verification failed'
    [IO.File]::WriteAllBytes($key, $originalKey)
    $env:FDUPDATE_PUBLIC_KEY_SHA256 = Get-Digest $key

    Write-SignedFixture @{ version = '0.0.1-fixture' }
    Reject 'Signed release version, source and single artifact'
    Write-SignedFixture @{ provenance = @{ source_commit = ('3' * 40); build_recipe_sha256 = ('2' * 64) } }
    Reject 'Signed release version, source and single artifact'
    Write-SignedFixture @{} @{ kind = 'binary' }
    Reject 'Signed artifact identity'
    Write-SignedFixture @{} @{ license_evidence_sha256 = ('3' * 64) }
    Reject 'Signed artifact identity'
    [IO.File]::Copy($sdkPath, (Join-Path $inbox 'unrelated.zip'))
    Write-SignedFixture @{} @{ name = 'unrelated.zip'; url = 'https://example.com/releases/unrelated.zip' }
    Reject 'FDEC-051 verification failed'
    Write-SignedFixture

    Invoke-Stage
    $expected = '[{"product":"fixture-product","component":"fixture-sdk","platform":"linux","architecture":"x86_64","artifact":"' + $sdkName + '"}]'
    if ((Get-Content -Raw (Join-Path $stage 'publications.json')).TrimEnd() -cne $expected -or
        (Test-Path -LiteralPath (Join-Path $stage '.signature-inputs')) -or
        (Get-Content -Raw (Join-Path $stage $sdkName)) -cne 'sdk' -or
        (Get-FileHash (Join-Path $stage 'fdupdate-publish.py')).Hash -cne (Get-FileHash $CanonicalPublisher).Hash -or
        (Get-FileHash (Join-Path $stage '.github/workflows/fdupdate-release.yml')).Hash -cne
        (Get-FileHash (Join-Path $recipeDir 'publish.yml')).Hash) {
        throw 'Unexpected publisher handoff.'
    }
    Test-Publication
    $priorHandoff = (Get-FileHash (Join-Path $stage 'publications.json')).Hash
    $caught = $null
    try { Invoke-Stage }
    catch { $caught = $_ }
    if ($null -eq $caught -or (Get-FileHash (Join-Path $stage 'publications.json')).Hash -cne $priorHandoff) {
        throw 'A repeat stage must preserve its existing handoff.'
    }
    Remove-Item -LiteralPath $stage -Recurse -Force

    $bundlePath = Join-Path $root 'release-inputs.zip'
    $bundle = [IO.Compression.ZipFile]::Open($bundlePath, [IO.Compression.ZipArchiveMode]::Create)
    try {
        $entries = @{
            "inbox/$sdkName" = $sdkPath; 'fdupdate-publish.py' = $publisherInput
            'fdec-release-manifest' = $verifierInput; 'public-key.bin' = $key
            'artifact-manifest.json' = $signedManifest; 'artifact-manifest.sig' = $signature
        }
        foreach ($name in $entries.Keys) {
            $null = [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($bundle, $entries[$name], $name)
        }
    } finally { $bundle.Dispose() }
    $expanded = Join-Path $root 'expanded'
    Expand-ReleaseInputs $bundlePath (Get-Digest $bundlePath) $expanded $sdkName
    $expandedVerifier = Join-Path $expanded 'fdec-release-manifest'
    if ($env:OS -ceq 'Windows_NT') {
        Move-Item -LiteralPath $expandedVerifier -Destination "$expandedVerifier.exe"
        $expandedVerifier += '.exe'
    } else {
        & chmod 0500 -- $expandedVerifier
        if ($LASTEXITCODE -ne 0) { throw 'Could not set fixture verifier permissions.' }
    }
    & $self -Workspace $workspace -Inbox (Join-Path $expanded 'inbox') `
        -Publisher (Join-Path $expanded 'fdupdate-publish.py') -Verifier $expandedVerifier `
        -TrustedPublicKey (Join-Path $expanded 'public-key.bin') `
        -SignedManifest (Join-Path $expanded 'artifact-manifest.json') `
        -DetachedSignature (Join-Path $expanded 'artifact-manifest.sig')
    Test-Publication
    Remove-Item -LiteralPath $stage -Recurse -Force

    $env:GITHUB_EVENT_NAME = 'push'
    Reject 'manual workflow ref'
    $env:GITHUB_EVENT_NAME = 'workflow_dispatch'
    $env:GITHUB_REF = 'refs/tags/example'
    Reject 'manual workflow ref'
    $env:GITHUB_REF = 'refs/heads/main'
    $env:FDUPDATE_APPROVED_SHA = 'b' * 40
    Reject 'approved source revision'
    $env:FDUPDATE_APPROVED_SHA = $env:GITHUB_SHA
    $env:FDUPDATE_APPROVED_MANIFEST_SHA256 = 'c' * 64
    Reject 'exact protected release manifest approval'

    $manifest.d007 = $null
    Write-Manifest
    Reject 'gate evidence'
    $manifest.d007 = $gate
    $manifest.d008 = $null
    Write-Manifest
    Reject 'gate evidence'
    $manifest.d008 = $gate
    $manifest.operator = $null
    Write-Manifest
    Reject 'gate evidence'
    $manifest.operator = $gate
    $manifest.code_license = $null
    Write-Manifest
    Reject 'license evidence'
    $manifest.code_license = $gate
    $manifest.publication.artifact = '../escape'
    Write-Manifest
    Reject 'Approved FDUpdate destination'
    foreach ($reservedName in @('Publications.JSON', 'FDUpdate-Publish.py')) {
        $manifest.publication.artifact = $reservedName
        Write-Manifest
        Reject 'conflicts with the publisher handoff'
    }
    $manifest.publication.artifact = $sdkName
    $manifest.publication.platform = 'darwin'
    Write-Manifest
    Reject 'Approved FDUpdate destination'
    $manifest.publication.platform = 'linux'
    $manifest.publication.project_key = 'another-repository'
    Write-Manifest
    Reject 'Approved FDUpdate destination'
    $manifest.publication.project_key = $env:FDUPDATE_PROJECT_KEY
    $manifest.publication.origin = 'https://different.example.invalid'
    Write-Manifest
    Reject 'Approved FDUpdate destination'
    $manifest.publication.origin = $env:FDUPDATE_ORIGIN
    $manifest.publication.comment = 'Unchecked public comment.'
    Write-Manifest
    Reject 'Approved FDUpdate destination'
    $manifest.publication.comment = "Invalid`npublic comment."
    $env:PUBLICATION_COMMENT = $manifest.publication.comment
    Write-Manifest
    Reject 'Approved FDUpdate destination'
    $env:PUBLICATION_COMMENT = $codeComment
    $manifest.publication.comment = $codeComment

    $manifest.bytes = 4
    Write-Manifest
    Reject 'Artifact size differs'
    $manifest.bytes = 3
    $manifest.sha256 = 'd' * 64
    Write-Manifest
    Reject 'Staged artifact integrity'
    $manifest.sha256 = $digest

    foreach ($kind in @('cli', 'server')) {
        $env:FDUPDATE_TARGET = $kind
        $manifest.target = $kind
        $manifest.publication.component = "fixture-$kind"
        $manifest.publication.artifact = "fixture-$kind.zip"
        [IO.File]::Copy($sdkPath, (Join-Path $inbox $manifest.publication.artifact))
        Write-Manifest
        Write-SignedFixture
        Invoke-Stage
        Test-Publication
        Remove-Item -LiteralPath $stage -Recurse -Force
    }

    $manifest.target = 'model'
    $env:FDUPDATE_TARGET = 'model'
    $manifest.code_license = $null
    $manifest.publication.component = 'fixture-model'
    $manifest.publication.artifact = $modelName
    $manifest.publication.comment = 'Synthetic independently cleared model.'
    $env:PUBLICATION_COMMENT = $manifest.publication.comment
    $manifest.bytes = 543424688
    Write-Manifest
    Reject 'size boundary'
    $manifest.bytes = 3
    $manifest.model = [ordered]@{ admission = $gate; rights = $null }
    Write-Manifest
    Reject 'redistribution rights'
    $manifest.model.rights = 'sha256:' + ('e' * 64)
    Write-Manifest
    Reject 'exact model admission'
    $env:FDUPDATE_APPROVED_MODEL_SHA256 = $digest
    [IO.File]::Copy($sdkPath, (Join-Path $inbox $modelName))
    Write-SignedFixture @{} @{ model_admission_sha256 = ('3' * 64) }
    Reject 'Signed model admission'
    Write-SignedFixture
    Invoke-Stage
    $actual = Get-Content -Raw (Join-Path $stage 'publications.json') | ConvertFrom-Json
    if ($actual.component -cne 'fixture-model' -or $actual.artifact -cne $modelName) {
        throw 'Unexpected model handoff.'
    }
    Test-Publication

    if ($workflowTemplate -notmatch '(?m)^on:\r?\n  workflow_dispatch:\r?$' -or
        $workflowTemplate -notmatch 'id-token: write' -or
        $workflowTemplate -notmatch 'environment: fdupdate-release' -or
        $workflowTemplate -notmatch 'actions/checkout@[0-9a-f]{40}' -or
        $workflowTemplate -notmatch 'docs/release/fdupdate/Stage-Release.ps1' -or
        $workflowTemplate -cnotmatch '(?m)^    runs-on: ubuntu-24\.04\r?$' -or
        $workflowTemplate -cnotmatch 'Get-ReleaseInputs\.ps1' -or
        $workflowTemplate -cnotmatch '(?s)Save-ReleaseInputs.*Expand-ReleaseInputs.*Stage-Release\.ps1.*Publish with FDUpdate repository authority' -or
        $workflowTemplate -cnotmatch '(?s)Publish with FDUpdate repository authority.*\$\{\{ secrets\.FDUPDATE_PUBLISHING_SECRET \}\}' -or
        [regex]::Matches($workflowTemplate, '\$\{\{ secrets\.').Count -ne 1 -or
        $workflowTemplate -match 'Test-ReleaseInputs|/var/lib/fdec-release|self-hosted' -or
        $workflowTemplate -cnotmatch '(?m)^ {10}python3 -I -S "\$GITHUB_WORKSPACE/fdupdate-publish\.py"\r?$' -or
        $workflowTemplate -match 'Test-StageRelease|cargo test|test_publication.py' -or
        $workflowTemplate -match '(?m)^  (push|pull_request|schedule|workflow_call|repository_dispatch):') {
        throw 'Unexpected workflow admission or command wiring.'
    }
    'PASS: manual publication template, exact SDK/CLI/server/model handoff and negative gates.'
} finally {
    foreach ($name in $testEnv) { [Environment]::SetEnvironmentVariable($name, $saved[$name]) }
    if (Test-Path $root) { Remove-Item -LiteralPath $root -Recurse -Force }
}
