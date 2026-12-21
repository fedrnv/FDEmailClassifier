# SPDX-License-Identifier: Apache-2.0
param([Parameter(Mandatory)][string]$Scratch)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/Get-ReleaseInputs.ps1"
. "$PSScriptRoot/GitHub-ReleaseInputs.ps1"

function Assert-Rejected([scriptblock]$Action, [string]$Expected) {
    try { & $Action } catch {
        if ($_.Exception.Message -like "*$Expected*") { return }
        throw
    }
    throw "Expected rejection: $Expected"
}

function New-FixtureZip([string]$Path, [string[]]$Names, [int]$Attributes = 0, [int]$KeyBytes = 32) {
    $file = [IO.File]::Open($Path, [IO.FileMode]::CreateNew)
    try {
        $zip = [IO.Compression.ZipArchive]::new($file, [IO.Compression.ZipArchiveMode]::Create)
        try {
            foreach ($name in $Names) {
                $entry = $zip.CreateEntry($name)
                $entry.ExternalAttributes = $Attributes
                $stream = $entry.Open()
                try {
                    $length = if ($name -ceq 'public-key.bin') { $KeyBytes } else { 1 }
                    $bytes = [byte[]]::new($length)
                    $stream.Write($bytes, 0, $bytes.Length)
                } finally { $stream.Dispose() }
            }
        } finally { $zip.Dispose() }
    } finally { $file.Dispose() }
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

$origin = 'https://inputs.example.test'
$url = "$origin/releases/exact.zip"
Assert-ReleaseInputUrl $origin $url
foreach ($bad in @(
    "$origin.evil.test/releases/exact.zip",
    "$origin/@evil.test/exact.zip",
    "$origin/releases/../exact.zip",
    "$origin/releases/x.zip?signature=value",
    'http://inputs.example.test/exact.zip',
    'https://inputs.example.test:443/exact.zip'
)) { Assert-Rejected { Assert-ReleaseInputUrl $origin $bad } 'approved HTTPS origin' }

# Intercept transport locally. Every rejection has to occur before staging.
if (Test-Path Alias:curl) { Remove-Item Alias:curl }
function curl {
    $script:curlArgs = $args
    $global:LASTEXITCODE = $script:curlExit
    $script:curlStatus
}
$curlStatus = '200'
$curlExit = 0
Save-ReleaseInputs $origin $url 'unused.zip'
if ($curlArgs[0] -cne '--disable' -or '--location' -cin $curlArgs -or
    ($curlArgs -join ' ') -cnotlike '*--proto =https*' -or $curlArgs[-1] -cne $url) {
    throw 'The curl transport flags differ from the approved route.'
}
$curlStatus = '302'
Assert-Rejected { Save-ReleaseInputs $origin $url 'unused.zip' } 'Could not download'
$curlStatus = '200'
$curlExit = 63
Assert-Rejected { Save-ReleaseInputs $origin $url 'unused.zip' } 'Could not download'

# Exercise GitHub API record handling without a credential or network access.
$expectedDigest = 'a' * 64
$name = Get-SdkStageName '2' $expectedDigest
$approval = @{
    schema = 'fdec-sdk-staging-input/v1'
    draft_release_id = '11'; asset_id = '22'
    asset_name = 'sdk-inputs.zip'; asset_size = 1024
    zip_sha256 = $expectedDigest; artifact = 'fdemailclassifier-sdk-fixture.tar.gz'
}
$records = @{
    'releases/assets/22' = @{
        id = 22; state = 'uploaded'; name = 'sdk-inputs.zip'; digest = "sha256:$expectedDigest"; size = 1024
    }
    'actions/workflows/stage-sdk.yml/runs?branch=main&event=workflow_dispatch&per_page=1' = @{
        workflow_runs = @(@{
            id = 33; path = '.github/workflows/stage-sdk.yml'
            repository = @{ full_name = 'fedrnv/FDEmailClassifier' }
            head_repository = @{ full_name = 'fedrnv/FDEmailClassifier' }
            head_branch = 'main'; event = 'workflow_dispatch'; run_attempt = 2
            status = 'completed'; conclusion = 'success'
        })
    }
    "actions/runs/33/artifacts?per_page=2&name=$name" = @{
        total_count = 1; artifacts = @(@{
            id = 44; name = $name; digest = "sha256:$expectedDigest"; expired = $false; size_in_bytes = 1024
        })
    }
}
$latestRoute = 'actions/workflows/stage-sdk.yml/runs?branch=main&event=workflow_dispatch&per_page=1'
$run = $records[$latestRoute].workflow_runs[0]
$records['actions/runs/33'] = $run
$asset = $records['releases/assets/22']
$result = $records["actions/runs/33/artifacts?per_page=2&name=$name"]
function Get-GitHubInputRecord([string]$Resource) {
    $records[$Resource]
}

Assert-GitHubDraftSdkInput $approval
$approval.asset_id = '22/../33'
Assert-Rejected { Assert-GitHubDraftSdkInput $approval } 'numeric GitHub ID'
$approval.asset_id = '22'
$approval.zip_sha256 = 'c' * 64
Assert-Rejected { Assert-GitHubDraftSdkInput $approval } 'reviewed ZIP identity'
$approval.zip_sha256 = $expectedDigest
$asset.name = 'wrong-inputs.zip'
Assert-Rejected { Assert-GitHubDraftSdkInput $approval } 'reviewed ZIP identity'
$asset.name = $approval.asset_name
$asset.state = 'starter'
Assert-Rejected { Assert-GitHubDraftSdkInput $approval } 'reviewed ZIP identity'
$asset.state = 'uploaded'

$curlExit = 0
Save-GitHubDraftSdkInput '22' 'unused.zip'
if ('--location-trusted' -cin $curlArgs -or ($curlArgs -join ' ') -cnotlike '*--proto-redir =https*' -or
    $curlArgs[-1] -cne 'https://api.github.com/repos/fedrnv/FDEmailClassifier/releases/assets/22') {
    throw 'The draft asset transport used an unexpected route.'
}
$curlExit = 22
Assert-Rejected { Save-GitHubDraftSdkInput '22' 'unused.zip' } 'Could not download'
$curlExit = 0

foreach ($selectedRun in @('', '33')) {
    $staged = Get-StagedSdkInput $selectedRun $expectedDigest
    if ($staged.RunId -cne '33' -or $staged.Attempt -cne '2' -or $staged.ArtifactId -cne '44' -or
        $staged.Name -cne $name) { throw 'Wrong staged ZIP selected.' }
}
$run.run_attempt = 3
Assert-Rejected { Get-StagedSdkInput '' $expectedDigest } 'current SDK staging attempt'
$run.run_attempt = 2
$run.status = 'in_progress'
Assert-Rejected { Get-StagedSdkInput '' $expectedDigest } 'successful manual main run'
$run.status = 'completed'
$run.head_branch = 'other'
Assert-Rejected { Get-StagedSdkInput '33' $expectedDigest } 'successful manual main run'
$run.head_branch = 'main'
Assert-Rejected { Get-StagedSdkInput '' ('b' * 64) } 'current SDK staging attempt'
$result.artifacts[0].digest = 'sha256:' + ('b' * 64)
Assert-Rejected { Get-StagedSdkInput '33' $expectedDigest } 'current SDK staging attempt'
$result.artifacts[0].digest = "sha256:$expectedDigest"
$result.artifacts[0].expired = $true
Assert-Rejected { Get-StagedSdkInput '33' $expectedDigest } 'current SDK staging attempt'
$result.artifacts[0].expired = $false
$result.total_count = 2
Assert-Rejected { Get-StagedSdkInput '33' $expectedDigest } 'current SDK staging attempt'
$temp = (Resolve-Path -LiteralPath $Scratch).Path
$root = (New-Item -ItemType Directory -Path (Join-Path $temp ('fdec-input-test-' + [guid]::NewGuid()))).FullName
try {
    $artifact = 'sdk.tar.gz'
    $names = @("inbox/$artifact", 'fdupdate-publish.py', 'fdec-release-manifest', 'public-key.bin',
        'artifact-manifest.json', 'artifact-manifest.sig')
    $archive = Join-Path $root 'input.zip'
    $destination = Join-Path $root 'extracted'
    $sha = New-FixtureZip $archive $names
    Assert-Rejected { Expand-ReleaseInputs $archive ('0' * 64) $destination $artifact } 'protected approval'
    if (Test-Path -LiteralPath $destination) { throw 'A rejected digest was unpacked.' }
    Expand-ReleaseInputs $archive $sha $destination $artifact
    if (@(Get-ChildItem -LiteralPath $destination -Recurse -File).Count -ne $names.Count -or
        !(Test-Path -LiteralPath (Join-Path $destination "inbox/$artifact") -PathType Leaf)) {
        throw 'The exact input bundle did not unpack.'
    }

    $invalidEntries = @(
        @{File = 'traversal'; Names = @('../sdk.tar.gz') + $names[1..5]},
        @{File = 'duplicate'; Names = @($names[1]) + $names[1..5]},
        @{File = 'missing'; Names = $names[0..4]},
        @{File = 'link'; Names = $names; Attributes = -1610612736},
        @{File = 'large'; Names = $names; KeyBytes = 33}
    )
    foreach ($case in $invalidEntries) {
        $archive = Join-Path $root ($case.File + '.zip')
        $destination = Join-Path $root $case.File
        $options = @{}
        if ($case.ContainsKey('Attributes')) { $options.Attributes = $case.Attributes }
        if ($case.ContainsKey('KeyBytes')) { $options.KeyBytes = $case.KeyBytes }
        $sha = New-FixtureZip $archive $case.Names @options
        Assert-Rejected { Expand-ReleaseInputs $archive $sha $destination $artifact } 'Unexpected release input'
        if (Test-Path -LiteralPath $destination) { throw 'A rejected inventory was unpacked.' }
    }
} finally {
    if ((Split-Path -Parent $root).TrimEnd('\', '/') -cne $temp.TrimEnd('\', '/')) { throw 'Unexpected scratch parent.' }
    Remove-Item -LiteralPath $root -Recurse -Force
}
Write-Output 'PASS: hosted release inputs and negative boundaries'
