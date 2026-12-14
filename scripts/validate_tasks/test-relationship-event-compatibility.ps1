param([string]$Root = (Resolve-Path "$PSScriptRoot/../..").Path)
$ErrorActionPreference = 'Stop'

function Assert-Rejected([scriptblock]$Run, [string]$Expected) {
    try { $null = & $Run }
    catch {
        if ($_.Exception.Message -like $Expected) { return }
        throw
    }
    throw "Expected rejection: $Expected"
}

$validator = Join-Path $PSScriptRoot 'repository.ps1'
$publication = '540eecd723eaff1ed4acae9ce86e02834ad70ac7'
$relationshipPath = 'Tasks/items/quality/FDEC-093-targeted-integration-gate/events/20261214T120753Z-fdec325-dependency-added.md'
$cutoff = [DateTimeOffset]::Parse('2026-12-14T12:07:53Z')
$eventHash = 'b079c424bed66ea754b2fa1e71821d1c7c515d80c32a7fca38b666ee50df158b'

# The published readback can run the same assertions against the current tree.
$current = . $validator -Root $Root -AsObject
$gate = $current['FDEC-093']
$before = Epic-Snapshot $gate ($cutoff.AddTicks(-1))
$after = Epic-Snapshot $gate $cutoff
$path = Join-Path $Root $relationshipPath
if ((Get-IdentityHash $path) -cne $eventHash -or $before.paths -contains $path -or $after.paths -cnotcontains $path -or
    $before.dependencies -cnotcontains 'FDEC-324' -or $before.dependencies -contains 'FDEC-325' -or
    ($after.dependencies -join ',') -cne ((@($before.dependencies) + 'FDEC-325') -join ',') -or
    ((Epic-Snapshot $gate ([DateTimeOffset]::MaxValue)).dependencies -join ',') -cne ($gate.dependencies -join ',') -or
    @($gate.dependencies | Where-Object { $_ -ceq 'FDEC-325' }).Count -ne 1) {
    throw 'Current and historical FDEC-093 dependency replay differ'
}
$epic = $current['FDEC-EPIC-D011']
$membership = Epic-Snapshot $epic ([DateTimeOffset]::MaxValue)
if ($membership.members -cnotcontains 'FDEC-325' -or
    ($membership.members -join ',') -cne ($epic.members -join ',')) {
    throw 'Ordinary membership additions differ in snapshot replay'
}

$temp = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\', '/')
$fixture = Join-Path $temp ("fdec326-" + [guid]::NewGuid().ToString('N'))
if ([IO.Path]::GetDirectoryName($fixture) -cne $temp -or (Test-Path -LiteralPath $fixture)) {
    throw 'Unsafe fixture path'
}
git -C $Root worktree add --quiet --detach $fixture $publication
if ($LASTEXITCODE -ne 0) { throw 'Cannot create disposable Git fixture' }
try {
    $legacy = Join-Path $fixture 'scripts/validate_tasks/repository.ps1'
    Assert-Rejected { & $legacy -Root $fixture -AsObject } 'Unsupported relationship amendment'
    $known = Join-Path $fixture $relationshipPath
    $original = [IO.File]::ReadAllBytes($known)
    $copy = Join-Path (Split-Path $known) '20261214T120754Z-unrecognized-dependency.md'
    [IO.File]::WriteAllBytes($copy, $original)
    Assert-Rejected { & $validator -Root $fixture -AsObject } 'Duplicate event identity'
    $newEvent = [IO.File]::ReadAllText($copy).Replace(
        '531f558f-851f-4a31-bde8-9de4e2596b76', 'd4a9fcb0-731e-4567-90a0-0d05df5e581b')
    [IO.File]::WriteAllText($copy, $newEvent)
    Assert-Rejected { & $validator -Root $fixture -AsObject } 'Unsupported relationship amendment'
    [IO.File]::Delete($copy)

    $changed = "Accepted dependency event identity changed or missing: $relationshipPath"
    [IO.File]::AppendAllText($known, "`nChanged fixture content.`n")
    Assert-Rejected { Get-AcceptedDeveloperAdoption $fixture } $changed
    Assert-Rejected { & $validator -Root $fixture -AsObject } 'Immutable record changed:*'
    git -C $fixture add -- $relationshipPath
    if ($LASTEXITCODE -ne 0) { throw 'Cannot stage tampered fixture event' }
    git -C $fixture -c user.name=Fixture -c user.email=fixture@example.invalid commit --quiet -m 'Tamper with fixture baseline event'
    if ($LASTEXITCODE -ne 0) { throw 'Cannot commit tampered fixture event' }
    [IO.File]::WriteAllBytes($known, $original)
    Assert-Rejected { Get-AcceptedDeveloperAdoption $fixture } $changed

    [IO.File]::Delete($known)
    git -C $fixture add -u -- $relationshipPath
    if ($LASTEXITCODE -ne 0) { throw 'Cannot stage missing fixture event' }
    git -C $fixture -c user.name=Fixture -c user.email=fixture@example.invalid commit --quiet -m 'Remove fixture baseline event'
    if ($LASTEXITCODE -ne 0) { throw 'Cannot commit missing fixture event' }
    Assert-Rejected { & $validator -Root $fixture -AsObject } $changed

    git -C $fixture checkout --quiet --detach "$publication^"
    if ($LASTEXITCODE -ne 0) { throw 'Cannot check out event publication predecessor' }
    $predecessor = & $validator -Root $fixture -AsObject
    if (($predecessor['FDEC-093'].dependencies -join ',') -cne ($before.dependencies -join ',')) {
        throw 'Predecessor and historical dependency replay differ'
    }
    [IO.File]::WriteAllBytes($known, $original)
    $unpublished = "Accepted dependency event lacks published ancestry: $relationshipPath"
    Assert-Rejected { & $validator -Root $fixture -AsObject } $unpublished
    git -C $fixture add -- $relationshipPath
    if ($LASTEXITCODE -ne 0) { throw 'Cannot stage unpublished fixture event' }
    git -C $fixture -c user.name=Fixture -c user.email=fixture@example.invalid commit --quiet -m 'Copy event without publication ancestry'
    if ($LASTEXITCODE -ne 0) { throw 'Cannot commit unpublished fixture event' }
    Assert-Rejected { & $validator -Root $fixture -AsObject } $unpublished
    Write-Output 'PASS: exact relationship replay, historical cutoff, ordinary membership and negative identity fixtures'
} finally {
    git -C $Root worktree remove --force $fixture
    if ($LASTEXITCODE -ne 0) { throw "Cannot remove disposable Git fixture: $fixture" }
}
