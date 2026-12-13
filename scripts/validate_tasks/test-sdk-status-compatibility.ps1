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
$fixture = Join-Path $temp ("fdec318-" + [guid]::NewGuid().ToString('N'))
if ([IO.Path]::GetDirectoryName($fixture) -cne $temp -or (Test-Path -LiteralPath $fixture)) {
    throw 'Unsafe fixture path'
}
# Keep the accepted states stable if later work resumes these tasks.
$baseline = 'b1e34b1b294878b042b36914c252e9da070d27f4'
git -C $Root worktree add --quiet --detach $fixture $baseline
if ($LASTEXITCODE -ne 0) { throw 'Cannot create disposable Git fixture' }
try {
    $records = & $validator -Root $fixture -AsObject
    foreach ($task in 'FDEC-022', 'FDEC-029', 'FDEC-030', 'FDEC-031') {
        if ($records[$task].status -cne 'Blocked') { throw "Unexpected accepted status: $task" }
    }
    Write-Output 'PASS: accepted SDK and legacy status projection'

    $eventDirectory = 'Tasks/items/foundation/FDEC-029-native-rust-sdk/events'
    $known = "$eventDirectory/20261212T144944214826Z-codex-status-changed.md"
    $knownPath = Join-Path $fixture $known
    $unknown = Join-Path $fixture "$eventDirectory/test-unpublished-status.md"
    $now = [DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ')
    $id = [guid]::NewGuid().ToString()
    $event = @"
---
schema: fdtasks-event/v3
event_id: $id
task_id: FDEC-029
event_type: status-changed
created_at: $now
actor: fixture
base_revision: "$baseline"
server_revision: null
---

Blocked -> In Progress. An unpublished transition using the manual spelling.
"@
    [IO.File]::WriteAllText($unknown, $event + "`n")
    Assert-Rejected { & $validator -Root $fixture -AsObject } 'Ambiguous status transition'
    [IO.File]::Delete($unknown)

    $original = [IO.File]::ReadAllBytes($knownPath)
    [IO.File]::AppendAllText($knownPath, "`nChanged fixture content.`n")
    $changed = "Accepted SDK status event identity changed: $known"
    Assert-Rejected { Get-AcceptedDeveloperAdoption $fixture } $changed
    git -C $fixture add -- $known
    if ($LASTEXITCODE -ne 0) { throw 'Cannot stage changed fixture identity' }
    git -C $fixture -c user.name=Fixture -c user.email=fixture@example.invalid commit --quiet -m 'Change fixture HEAD blob'
    if ($LASTEXITCODE -ne 0) { throw 'Cannot commit changed fixture identity' }
    [IO.File]::WriteAllBytes($knownPath, $original)
    Assert-Rejected { Get-AcceptedDeveloperAdoption $fixture } $changed

    git -C $fixture update-index --force-remove -- $known
    if ($LASTEXITCODE -ne 0) { throw 'Cannot remove fixture HEAD path from index' }
    git -C $fixture -c user.name=Fixture -c user.email=fixture@example.invalid commit --quiet -m 'Remove fixture HEAD path'
    if ($LASTEXITCODE -ne 0) { throw 'Cannot commit missing fixture identity' }
    Assert-Rejected { Get-AcceptedDeveloperAdoption $fixture } "Accepted SDK status event not in HEAD: $known"
    Write-Output 'PASS: unpublished spelling and changed or missing accepted identity are rejected'
} finally {
    git -C $Root worktree remove --force $fixture
    if ($LASTEXITCODE -ne 0) { throw "Cannot remove disposable Git fixture: $fixture" }
}
