param([string]$Root = (Resolve-Path "$PSScriptRoot/../..").Path)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/identity.ps1"
. "$PSScriptRoot/developer-adoption.ps1"

function Assert-Rejected([scriptblock]$Run, [string]$Expected) {
    try { $null = & $Run }
    catch {
        if ($_.Exception.Message -ceq $Expected) { return }
        throw
    }
    throw "Expected rejection: $Expected"
}

$validator = Join-Path $PSScriptRoot 'repository.ps1'
$temp = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\', '/')
$fixture = Join-Path $temp ("fdec320-" + [guid]::NewGuid().ToString('N'))
if ([IO.Path]::GetDirectoryName($fixture) -cne $temp -or (Test-Path -LiteralPath $fixture)) {
    throw 'Unsafe fixture path'
}
$publication = '11575989f330d3786420d6aaa6e0aa3407777237'
$definition = 'Tasks/items/governance/FDEC-319-restore-adopted-developer-baseline/TASK.md'
git -C $Root worktree add --quiet --detach $fixture $publication
if ($LASTEXITCODE -ne 0) { throw 'Cannot create disposable Git fixture' }
try {
    $knownPath = Join-Path $fixture $definition
    $original = [IO.File]::ReadAllBytes($knownPath)
    $unknownDir = Join-Path $fixture 'Tasks/items/governance/FDEC-320-fixture'
    [void][IO.Directory]::CreateDirectory($unknownDir)
    $unknownPath = Join-Path $unknownDir 'TASK.md'
    $unknown = [IO.File]::ReadAllText($knownPath).Replace('id: FDEC-319', 'id: FDEC-320')
    [IO.File]::WriteAllText($unknownPath, $unknown)
    Assert-Rejected { & $validator -Root $fixture -AsObject } 'Unsupported dependency list'
    [IO.File]::Delete($unknownPath)

    $changed = "Accepted dependency definition identity changed: $definition"
    [IO.File]::AppendAllText($knownPath, "`nChanged fixture content.`n")
    Assert-Rejected { Get-AcceptedDeveloperAdoption $fixture } $changed
    git -C $fixture add -- $definition
    if ($LASTEXITCODE -ne 0) { throw 'Cannot stage changed fixture definition' }
    git -C $fixture -c user.name=Fixture -c user.email=fixture@example.invalid commit --quiet -m 'Change fixture HEAD definition'
    if ($LASTEXITCODE -ne 0) { throw 'Cannot commit changed fixture definition' }
    [IO.File]::WriteAllBytes($knownPath, $original)
    Assert-Rejected { Get-AcceptedDeveloperAdoption $fixture } $changed

    [IO.File]::Delete($knownPath)
    git -C $fixture add -u -- $definition
    if ($LASTEXITCODE -ne 0) { throw 'Cannot stage missing fixture definition' }
    git -C $fixture -c user.name=Fixture -c user.email=fixture@example.invalid commit --quiet -m 'Remove fixture HEAD definition'
    if ($LASTEXITCODE -ne 0) { throw 'Cannot commit missing fixture definition' }
    Assert-Rejected { Get-AcceptedDeveloperAdoption $fixture } "Accepted dependency definition not in HEAD: $definition"

    git -C $fixture checkout --quiet --detach "$publication^"
    if ($LASTEXITCODE -ne 0) { throw 'Cannot check out the predecessor' }
    [void][IO.Directory]::CreateDirectory((Split-Path $knownPath))
    [IO.File]::WriteAllBytes($knownPath, $original)
    $unpublished = "Accepted dependency definition lacks published ancestry: $definition"
    Assert-Rejected { Get-AcceptedDeveloperAdoption $fixture } $unpublished
    git -C $fixture add -- $definition
    if ($LASTEXITCODE -ne 0) { throw 'Cannot stage the unpublished definition' }
    git -C $fixture -c user.name=Fixture -c user.email=fixture@example.invalid commit --quiet -m 'Copy exact definition into unpublished history'
    if ($LASTEXITCODE -ne 0) { throw 'Cannot commit the unpublished definition' }
    Assert-Rejected { Get-AcceptedDeveloperAdoption $fixture } $unpublished
    Write-Output 'PASS: changed, missing and unpublished identities and other quoted dependency definitions are rejected'
} finally {
    git -C $Root worktree remove --force $fixture
    if ($LASTEXITCODE -ne 0) { throw "Cannot remove disposable Git fixture: $fixture" }
}
