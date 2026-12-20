# SPDX-License-Identifier: Apache-2.0
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path "$PSScriptRoot/../../..").Path
$policy = Join-Path $repo 'scripts/build/workflow-policy.ps1'
. $policy
. "$repo/scripts/validate_tasks/identity.ps1"

$local = Join-Path $repo 'local'
$fixture = Join-Path $local ('fdec054-graph-' + [guid]::NewGuid().ToString('N'))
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

function Copy-ReviewedInput([string]$Path) {
    $target = Join-Path $fixture $Path
    $null = New-Item -ItemType Directory -Path (Split-Path $target) -Force
    [IO.File]::Copy((Join-Path $repo $Path), $target)
}

$null = New-Item -ItemType Directory -Path $fixture
try {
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
    if (Invoke-FixtureGit status --porcelain) { throw 'Fixture restoration left changes' }
    Write-Output 'PASS: historical and reviewed inventories, workflow identity boundaries, and retained build checks'
}
finally {
    $resolved = (Resolve-Path -LiteralPath $fixture).Path
    if ($resolved -cne $fixture -or (Split-Path $resolved) -cne $local -or
        ((Get-Item -LiteralPath $resolved).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Fixture cleanup target changed'
    }
    Remove-Item -LiteralPath $resolved -Recurse -Force
}
