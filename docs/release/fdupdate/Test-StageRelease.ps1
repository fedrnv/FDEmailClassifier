# SPDX-License-Identifier: Apache-2.0
param([Parameter(Mandatory)][string]$CanonicalPublisher)

$ErrorActionPreference = 'Stop'
$root = Join-Path ([IO.Path]::GetTempPath()) ("fdec-release-test-" + [guid]::NewGuid())
$workspace = Join-Path $root 'repository'
$inbox = Join-Path $root 'inbox'
$manifestDir = Join-Path $workspace 'docs/release/fdupdate'
$publisherInput = (Resolve-Path -LiteralPath $CanonicalPublisher).Path
$stage = Join-Path $workspace '.fdupdate-stage'
$manifestPath = Join-Path $manifestDir 'release-manifest.json'
$sdkName = 'fdemailclassifier-rust-sdk-linux-x86_64-source.tar.gz'
$modelName = 'fdemailclassifier-model-linux-x86_64.tar.xz'
$gate = 'sha256:' + ('a' * 64)
$self = Join-Path $PSScriptRoot 'Stage-Release.ps1'
$workflowTemplate = Get-Content -Raw (Join-Path $PSScriptRoot 'fdupdate-release.yml')
$testEnv = @('GITHUB_EVENT_NAME', 'GITHUB_REPOSITORY', 'GITHUB_REF', 'GITHUB_WORKFLOW_REF',
    'GITHUB_SHA', 'FDUPDATE_APPROVED_SHA', 'FDUPDATE_APPROVED_MODEL_SHA256', 'FDUPDATE_TARGET',
    'RELEASE_VERSION', 'FDUPDATE_APPROVED_MANIFEST_SHA256')
$saved = @{}
foreach ($name in $testEnv) { $saved[$name] = [Environment]::GetEnvironmentVariable($name) }

function Write-Manifest([switch]$Uncommitted) {
    [IO.File]::WriteAllText($manifestPath, ($manifest | ConvertTo-Json -Depth 4))
    $env:FDUPDATE_APPROVED_MANIFEST_SHA256 = (Get-FileHash $manifestPath).Hash.ToLowerInvariant()
    if (!$Uncommitted) {
        git -C $workspace add -- docs/release/fdupdate/release-manifest.json
        if ($LASTEXITCODE) { throw 'Fixture git add failed.' }
        git -C $workspace -c user.name=Fixture -c user.email=fixture@example.invalid commit -q --allow-empty -m manifest
        if ($LASTEXITCODE) { throw 'Fixture commit failed.' }
        $env:GITHUB_SHA = git -C $workspace rev-parse HEAD
        $env:FDUPDATE_APPROVED_SHA = $env:GITHUB_SHA
    }
}

function Reject([string]$Message) {
    $caught = $null
    try { & $self -Workspace $workspace -Inbox $inbox -Publisher $publisherInput }
    catch { $caught = $_ }
    if ($null -eq $caught -or $caught.Exception.Message -notlike "*$Message*" -or (Test-Path $stage)) {
        throw "Expected failure with no staged output: $Message. Actual: $caught"
    }
}

try {
    New-Item -ItemType Directory -Path $manifestDir, $inbox | Out-Null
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
    $sdkPath = Join-Path $inbox $sdkName
    [IO.File]::WriteAllText($sdkPath, 'sdk')
    $digest = (Get-FileHash $sdkPath).Hash.ToLowerInvariant()
    $manifest = [ordered]@{
        schema = 'fdec-fdupdate-manifest/v1'; version = $env:RELEASE_VERSION; target = 'sdk'
        package_source = $env:GITHUB_SHA; bytes = 3; sha256 = $digest
        d007 = $gate; d008 = $gate; operator = $gate; model = $null
    }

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
    & $self -Workspace $workspace -Inbox $inbox -Publisher $publisherInput
    $expected = '[{"product":"fdemailclassifier","component":"rust-sdk-source","platform":"linux","architecture":"x86_64","artifact":"' + $sdkName + '"}]'
    if ((Get-Content -Raw (Join-Path $stage 'publications.json')).TrimEnd() -cne $expected -or
        (Get-Content -Raw (Join-Path $stage $sdkName)) -cne 'sdk' -or
        (Get-FileHash (Join-Path $stage 'fdupdate-publish.py')).Hash -cne (Get-FileHash $CanonicalPublisher).Hash -or
        (Get-FileHash (Join-Path $stage '.github/workflows/fdupdate-release.yml')).Hash -cne
        (Get-FileHash (Join-Path $recipeDir 'publish.yml')).Hash) {
        throw 'Unexpected publisher handoff.'
    }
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

    $manifest.bytes = 4
    Write-Manifest
    Reject 'Artifact size differs'
    $manifest.bytes = 3
    $manifest.sha256 = 'd' * 64
    Write-Manifest
    Reject 'Staged artifact integrity'
    $manifest.sha256 = $digest
    $manifest.target = 'model'
    $env:FDUPDATE_TARGET = 'model'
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
    & $self -Workspace $workspace -Inbox $inbox -Publisher $publisherInput
    $actual = Get-Content -Raw (Join-Path $stage 'publications.json') | ConvertFrom-Json
    if ($actual.component -cne 'model' -or $actual.artifact -cne $modelName) {
        throw 'Unexpected model handoff.'
    }

    if ($workflowTemplate -notmatch '(?m)^on:\r?\n  workflow_dispatch:\r?$' -or
        $workflowTemplate -notmatch 'id-token: write' -or
        $workflowTemplate -notmatch 'environment: fdupdate-release' -or
        $workflowTemplate -notmatch 'actions/checkout@[0-9a-f]{40}' -or
        $workflowTemplate -notmatch 'docs/release/fdupdate/Stage-Release.ps1' -or
        $workflowTemplate -match '(?m)^  (push|pull_request|schedule|workflow_call|repository_dispatch):') {
        throw 'Unexpected workflow admission or command wiring.'
    }
    'PASS: manual publication template, exact SDK/model handoff and negative gates.'
} finally {
    foreach ($name in $testEnv) { [Environment]::SetEnvironmentVariable($name, $saved[$name]) }
    if (Test-Path $root) { Remove-Item -LiteralPath $root -Recurse -Force }
}
