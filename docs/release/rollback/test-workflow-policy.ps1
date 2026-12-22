# SPDX-License-Identifier: Apache-2.0
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path "$PSScriptRoot/../../..").Path
$policy = Join-Path $repo 'scripts/build/workflow-policy.ps1'
. $policy
. "$repo/scripts/validate_tasks/identity.ps1"

$local = Join-Path $repo 'local'
$fixture = Join-Path $local ('hosted-graph-' + [guid]::NewGuid().ToString('N'))
git -C $repo check-ignore --quiet -- $fixture
if ($LASTEXITCODE -ne 0) { throw 'Fixture must be ignored' }
$localEntry = New-Item -ItemType Directory -Path $local -Force
if ($localEntry.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Fixture parent is redirected' }

function Invoke-FixtureGit {
    git -C $fixture -c core.autocrlf=false -c user.name='Offline fixture' -c user.email='fixture@example.invalid' @args
    if ($LASTEXITCODE -ne 0) { throw "Fixture Git command failed: $args" }
}

function Assert-Rejected([string]$Scenario, [string]$ErrorPattern) {
    try { Assert-HostedBuildGraph $fixture }
    catch {
        if ($_.Exception.Message -like $ErrorPattern) { return }
        throw
    }
    throw "Workflow policy accepted $Scenario"
}

function Copy-ReviewedInput([string]$Path, [string]$Destination = $Path) {
    $target = Join-Path $fixture $Destination
    $null = New-Item -ItemType Directory -Path (Split-Path $target) -Force
    [IO.File]::Copy((Join-Path $repo $Path), $target)
}

$owned = $false
try {
    $null = New-Item -ItemType Directory -Path $fixture
    $owned = $true
    Invoke-FixtureGit init --quiet --template=
    Invoke-FixtureGit commit --quiet --allow-empty -m 'Historical fixture without hosted workflows'
    Assert-HostedBuildGraph $fixture

    Copy-ReviewedInput '.gitattributes'
    $literalInputs = [regex]::Matches([IO.File]::ReadAllText($policy), "(?m)^\s+'([^']+)' = '[a-f0-9]{64}'$")
    foreach ($match in $literalInputs) { Copy-ReviewedInput $match.Groups[1].Value }
    Invoke-FixtureGit add --all
    Invoke-FixtureGit commit --quiet -m 'Reviewed build-only fixture'
    Assert-HostedBuildGraph $fixture

    $cleanup = '.github/workflows/cleanup.yml'
    $build = '.github/workflows/build.yml'
    $extra = '.github/workflows/extra.yml'
    Copy-ReviewedInput $cleanup
    Assert-Rejected 'unstaged cleanup' 'Checkout and indexed hosted workflow inventories differ'
    Invoke-FixtureGit add -- $cleanup
    Assert-HostedBuildGraph $fixture
    Invoke-FixtureGit commit --quiet -m 'Reviewed build and cleanup fixture'
    Assert-HostedBuildGraph $fixture

    $extraFile = Join-Path $fixture $extra
    [IO.File]::Copy((Join-Path $fixture $cleanup), $extraFile)
    Assert-Rejected 'unexpected checkout workflow' 'Checkout and indexed hosted workflow inventories differ'
    Invoke-FixtureGit add -- $extra
    Assert-Rejected 'unexpected indexed workflow' 'Unreviewed hosted workflow inventory'
    Invoke-FixtureGit rm --force -- $extra

    $cleanupFile = Join-Path $fixture $cleanup
    [IO.File]::AppendAllText($cleanupFile, "`n# altered cleanup`n")
    Assert-Rejected 'modified cleanup checkout' "Unreviewed hosted build input: $cleanup"
    Invoke-FixtureGit add -- $cleanup
    [IO.File]::Copy((Join-Path $repo $cleanup), $cleanupFile, $true)
    Assert-Rejected 'altered staged cleanup' "Indexed hosted build input differs from reviewed checkout: $cleanup"
    Invoke-FixtureGit restore --staged -- $cleanup

    [IO.File]::Delete($cleanupFile)
    Assert-Rejected 'missing cleanup checkout' 'Checkout and indexed hosted workflow inventories differ'
    Invoke-FixtureGit add -u -- $cleanup
    Assert-Rejected 'staged removal of published cleanup' "Missing reviewed hosted workflow: $cleanup"
    Invoke-FixtureGit restore --staged --worktree -- $cleanup

    Invoke-FixtureGit rm -- $build
    Assert-Rejected 'staged removal of published build' "Missing reviewed hosted workflow: $build"
    Invoke-FixtureGit restore --staged --worktree -- $build

    $wrapper = 'scripts/build/package.ps1'
    [IO.File]::AppendAllText((Join-Path $fixture $wrapper), "`n# altered build wrapper`n")
    Assert-Rejected 'modified reviewed build wrapper' "Unreviewed hosted build input: $wrapper"
    Invoke-FixtureGit restore --worktree -- $wrapper
    Assert-HostedBuildGraph $fixture

    $publish = '.github/workflows/publish.yml'
    $template = 'docs/release/fdupdate/fdupdate-release.yml'
    $transport = 'docs/release/fdupdate/Get-ReleaseInputs.ps1'
    $stager = 'docs/release/fdupdate/Stage-Release.ps1'
    $reader = 'docs/release/fdupdate/GitHub-ReleaseInputs.ps1'
    $stage = '.github/workflows/stage-sdk.yml'
    $approval = 'docs/release/fdupdate/sdk-staging-input.json'
    $modelApproval = 'docs/release/fdupdate/model-staging-input.json'
    Copy-ReviewedInput $stage
    Assert-Rejected 'unstaged SDK stage' 'Checkout and indexed hosted workflow inventories differ'
    Invoke-FixtureGit add -- $stage
    Assert-Rejected 'SDK stage without tracked readers' 'Missing or unmerged indexed hosted build inputs'
    Copy-ReviewedInput $transport
    Copy-ReviewedInput $reader
    Copy-ReviewedInput $approval
    Invoke-FixtureGit add -- $transport $reader $approval
    Assert-Rejected 'staging without the reviewed model approval' 'Missing or unmerged indexed hosted build inputs'
    Copy-ReviewedInput $modelApproval
    Invoke-FixtureGit add -- $modelApproval
    Assert-HostedBuildGraph $fixture
    Invoke-FixtureGit commit --quiet -m 'Reviewed stage-only graph'
    [IO.File]::AppendAllText((Join-Path $fixture $stage), "`n# altered SDK stage`n")
    Assert-Rejected 'modified SDK stage' "Unreviewed hosted build input: $stage"
    Invoke-FixtureGit restore --worktree -- $stage
    [IO.File]::AppendAllText((Join-Path $fixture $approval), "`n ")
    Assert-Rejected 'modified SDK staging approval' "Unreviewed hosted build input: $approval"
    Invoke-FixtureGit restore --worktree -- $approval
    [IO.File]::AppendAllText((Join-Path $fixture $modelApproval), "`n ")
    Assert-Rejected 'modified model staging approval' "Unreviewed hosted build input: $modelApproval"
    Invoke-FixtureGit restore --worktree -- $modelApproval
    Assert-HostedBuildGraph $fixture

    Copy-ReviewedInput $template $publish
    Assert-Rejected 'unstaged publication' 'Checkout and indexed hosted workflow inventories differ'
    Invoke-FixtureGit add -- $publish
    Assert-Rejected 'publication without tracked inputs' 'Missing or unmerged indexed hosted build inputs'
    Copy-ReviewedInput $template
    Copy-ReviewedInput $stager
    Assert-Rejected 'untracked publication inputs' 'Missing or unmerged indexed hosted build inputs'
    Invoke-FixtureGit add -- $template $transport $stager $reader
    Assert-HostedBuildGraph $fixture
    Invoke-FixtureGit commit --quiet -m 'Reviewed dormant publication staged in fixture'
    Assert-HostedBuildGraph $fixture

    foreach ($path in @($publish, $template, $transport, $stager, $reader)) {
        $fullPath = Join-Path $fixture $path
        [IO.File]::AppendAllText($fullPath, "`n# altered publication input`n")
        Assert-Rejected "edited publication input $path" "Unreviewed hosted build input: $path"
        Invoke-FixtureGit add -- $path
        Invoke-FixtureGit restore --worktree --source=HEAD -- $path
        Assert-Rejected "mismatched indexed publication input $path" "Indexed hosted build input differs from reviewed checkout: $path"
        Invoke-FixtureGit restore --staged -- $path
    }

    $publishFile = Join-Path $fixture $publish
    [IO.File]::WriteAllText($publishFile, [IO.File]::ReadAllText($publishFile).Replace("`n", "`r`n"))
    Assert-Rejected 'CRLF installed publication' "Unreviewed hosted build input: $publish"
    Invoke-FixtureGit restore --worktree -- $publish

    [IO.File]::Delete((Join-Path $fixture $stager))
    Assert-Rejected 'missing checked-out stager' "Missing or redirected hosted build input: $stager"
    Invoke-FixtureGit add -u -- $stager
    Assert-Rejected 'removed indexed stager' 'Missing or unmerged indexed hosted build inputs'
    Invoke-FixtureGit restore --staged --worktree -- $stager

    Invoke-FixtureGit rm -- $publish
    Assert-Rejected 'staged removal of published publication' "Missing reviewed hosted workflow: $publish"
    Invoke-FixtureGit restore --staged --worktree -- $publish
    Assert-HostedBuildGraph $fixture
    if (Invoke-FixtureGit status --porcelain) { throw 'Fixture restoration left changes' }
    Write-Output 'PASS: historical and reviewed inventories, exact publication graph, and retained build and cleanup checks'
}
finally {
    if ($owned) {
        $resolved = (Resolve-Path -LiteralPath $fixture).Path
        if ($resolved -cne $fixture -or (Split-Path $resolved) -cne $local -or
            ((Get-Item -LiteralPath $resolved).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'Fixture cleanup target changed'
        }
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}
