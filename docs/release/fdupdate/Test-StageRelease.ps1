# SPDX-License-Identifier: Apache-2.0
param([Parameter(Mandatory)][string]$CanonicalPublisher, [string]$Python = 'python')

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
$wireTest = Join-Path $PSScriptRoot '../../../scripts/fdupdate/test_publication.py'
$codeComment = 'Free of charge. Commercial use allowed under applicable license terms. Synthetic release.'
$workflowTemplate = Get-Content -Raw (Join-Path $PSScriptRoot 'fdupdate-release.yml')
$testEnv = @('GITHUB_EVENT_NAME', 'GITHUB_REPOSITORY', 'GITHUB_REF', 'GITHUB_WORKFLOW_REF',
    'GITHUB_SHA', 'FDUPDATE_APPROVED_SHA', 'FDUPDATE_APPROVED_MODEL_SHA256', 'FDUPDATE_TARGET',
    'RELEASE_VERSION', 'FDUPDATE_APPROVED_MANIFEST_SHA256', 'PUBLICATION_COMMENT',
    'FDUPDATE_ORIGIN', 'FDUPDATE_PROJECT_KEY', 'FDUPDATE_KEY_ID')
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

function Test-Publication {
    & $Python -B $wireTest $stage $manifestPath
    if ($LASTEXITCODE) { throw 'Synthetic FDUpdate transport check failed.' }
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
    $expected = '[{"product":"fixture-product","component":"fixture-sdk","platform":"linux","architecture":"x86_64","artifact":"' + $sdkName + '"}]'
    if ((Get-Content -Raw (Join-Path $stage 'publications.json')).TrimEnd() -cne $expected -or
        (Get-Content -Raw (Join-Path $stage $sdkName)) -cne 'sdk' -or
        (Get-FileHash (Join-Path $stage 'fdupdate-publish.py')).Hash -cne (Get-FileHash $CanonicalPublisher).Hash -or
        (Get-FileHash (Join-Path $stage '.github/workflows/fdupdate-release.yml')).Hash -cne
        (Get-FileHash (Join-Path $recipeDir 'publish.yml')).Hash) {
        throw 'Unexpected publisher handoff.'
    }
    Test-Publication
    $priorHandoff = (Get-FileHash (Join-Path $stage 'publications.json')).Hash
    $caught = $null
    try { & $self -Workspace $workspace -Inbox $inbox -Publisher $publisherInput }
    catch { $caught = $_ }
    if ($null -eq $caught -or (Get-FileHash (Join-Path $stage 'publications.json')).Hash -cne $priorHandoff) {
        throw 'A repeat stage must preserve its existing handoff.'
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
    $manifest.code_license = $null
    Write-Manifest
    Reject 'license evidence'
    $manifest.code_license = $gate
    $manifest.publication.artifact = '../escape'
    Write-Manifest
    Reject 'Approved FDUpdate destination'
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
        & $self -Workspace $workspace -Inbox $inbox -Publisher $publisherInput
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
    & $self -Workspace $workspace -Inbox $inbox -Publisher $publisherInput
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
        $workflowTemplate -match '(?m)^  (push|pull_request|schedule|workflow_call|repository_dispatch):') {
        throw 'Unexpected workflow admission or command wiring.'
    }
    'PASS: manual publication template, exact SDK/CLI/server/model handoff and negative gates.'
} finally {
    foreach ($name in $testEnv) { [Environment]::SetEnvironmentVariable($name, $saved[$name]) }
    if (Test-Path $root) { Remove-Item -LiteralPath $root -Recurse -Force }
}
