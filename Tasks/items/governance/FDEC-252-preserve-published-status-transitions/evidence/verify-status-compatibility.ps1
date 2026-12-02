param([string]$Root = (Resolve-Path "$PSScriptRoot/../../../../..").Path)
$ErrorActionPreference = 'Stop'
. "$Root/scripts/validate_tasks/identity.ps1"
. "$Root/scripts/validate_tasks/developer-adoption.ps1"

$validator = Join-Path $Root 'scripts/validate_tasks/repository.ps1'
$records = & $validator -Root $Root -AsObject
if ($records['FDEC-022'].status -cne 'InProgress' -or
    $records['FDEC-252'].status -cne 'InProgress' -or
    $records['FDEC-102'].status -cne 'Done') {
    throw 'Unexpected current or legacy task projection'
}
Write-Output 'PASS: accepted status events and owner-approved overlap project correctly'

$accepted = Get-AcceptedDeveloperAdoption $Root
$pair = @(@{id='FDEC-EPIC-D003'}, @{id='FDEC-EPIC-D004'})
if (!(Test-AcceptedEpicOverlap $Root $pair)) { throw 'Approved Epic overlap rejected' }
if (Test-AcceptedEpicOverlap $Root (@($pair) + @{id='FDEC-EPIC-D005'})) { throw 'Third Epic was accepted' }
if (Test-AcceptedEpicOverlap $Root @(@{id='FDEC-EPIC-D003'}, @{id='FDEC-EPIC-D005'})) { throw 'Different Epic pair was accepted' }
if (Test-AcceptedEpicOverlap ([IO.Path]::GetTempPath()) $pair) { throw 'Overlap without a published HEAD was accepted' }

# Inject a changed digest without modifying any accepted file on disk.
$originalIdentity = (Get-Item Function:\Get-IdentityHash).ScriptBlock
$script:originalIdentity = $originalIdentity
$originalBinding = (Get-Item Function:\Test-IdentityBinding).ScriptBlock
$script:originalBinding = $originalBinding
$script:alteredName = '20261202T072929718Z-codex-status-changed-3e011a63.md'
function Get-IdentityHash([string]$Path) {
    if ([IO.Path]::GetFileName($Path) -ceq $script:alteredName) { return ('0' * 64) }
    return (& $script:originalIdentity $Path)
}
function Test-IdentityBinding([string]$Root, [string]$Path, [string]$Expected) {
    if ([IO.Path]::GetFileName($Path) -ceq $script:alteredName) { return $false }
    return (& $script:originalBinding $Root $Path $Expected)
}
try {
    $rejected = $false
    try { $null = Get-AcceptedDeveloperAdoption $Root }
    catch { if ($_.Exception.Message -like 'Accepted status event identity changed:*') { $rejected = $true } else { throw } }
    if (!$rejected) { throw 'Changed status identity was accepted' }
    $script:alteredName = '20261202T072929715Z-codex-scope-amended-26e6f997.md'
    if (Test-AcceptedEpicOverlap $Root $pair) { throw 'Changed overlap identity was accepted' }
} finally {
    Set-Item Function:\Get-IdentityHash $originalIdentity
    Set-Item Function:\Test-IdentityBinding $originalBinding
}
Write-Output 'PASS: altered known status and overlap identities and unrelated Epic sets are rejected'

# Exercise the real parser with a new, unrecognized event. This is a new
# task-owned file, created exclusively and removed by exact path in finally.
$eventDir = (Resolve-Path (Join-Path $Root 'Tasks/items/governance/FDEC-252-preserve-published-status-transitions/events')).Path
$eventPath = [IO.Path]::GetFullPath((Join-Path $eventDir ('test-unknown-' + [guid]::NewGuid().ToString('N') + '.md')))
if ([IO.Path]::GetDirectoryName($eventPath) -cne $eventDir) { throw 'Unsafe fixture path' }
$eventId = [guid]::NewGuid().ToString()
$eventText = @"
---
schema: fdtasks-event/v3
event_id: $eventId
task_id: FDEC-252
event_type: status-changed
created_at: 2099-01-01T00:00:00Z
actor: fixture
base_revision: null
server_revision: null
---

InProgress -> In Progress. This unrecognized format must not be accepted.
"@
$file = [IO.File]::Open($eventPath, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
try {
    $writer = [IO.StreamWriter]::new($file, [Text.UTF8Encoding]::new($false))
    try { $writer.Write($eventText) } finally { $writer.Dispose() }
    $rejected = $false
    try { $null = & $validator -Root $Root -AsObject }
    catch { if ($_.Exception.Message -ceq 'Ambiguous status transition') { $rejected = $true } else { throw } }
    if (!$rejected) { throw 'Unrecognized status event was accepted' }
} finally {
    $file.Dispose()
    [IO.File]::Delete($eventPath)
}
Write-Output 'PASS: unknown status form rejected by the repository validator'
