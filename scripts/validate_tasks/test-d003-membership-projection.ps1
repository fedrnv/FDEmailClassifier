param([string]$Root = (Resolve-Path "$PSScriptRoot/../..").Path)
$ErrorActionPreference = 'Stop'

function Assert-Rejected([scriptblock]$Run, [string]$Expected) {
    try { $null = & $Run }
    catch {
        if ($_.Exception.Message -ceq $Expected) { return }
        throw
    }
    throw "Expected rejection: $Expected"
}

$validator = Join-Path $PSScriptRoot 'repository.ps1'
$claim = '6ed69e892c5859494142575f4b2d8b3f3e47cc21'
$epicPath = 'Tasks/epics/FDEC-EPIC-D003'
$eventPath = "$epicPath/events/20261213T222352Z-FDEC-322-membership-recovered.md"
$cancelPath = 'Tasks/items/ai/FDEC-259-private-pilot-decision-package/events/20261204T214110000Z-codex-superseded.md'
$cutoff = [DateTimeOffset]::Parse('2026-12-13T22:23:52Z')
$state = . $validator -Root $Root -AsObject
$epic = $state['FDEC-EPIC-D003']
$before = Epic-Snapshot $epic ($cutoff.AddTicks(-1))
$after = Epic-Snapshot $epic $cutoff
if ($before.members.Count -ne 69 -or $before.members -cnotcontains 'FDEC-259' -or
    $after.members.Count -ne 68 -or $after.members -ccontains 'FDEC-259' -or
    @($after.members | Where-Object { $_ -ceq 'FDEC-260' }).Count -ne 1 -or
    (@($before.members | Where-Object { $_ -cne 'FDEC-259' }) -join ',') -cne ($after.members -join ',') -or
    $epic.members -ccontains 'FDEC-259' -or
    @($epic.members | Where-Object { $_ -ceq 'FDEC-260' }).Count -ne 1 -or
    $state['FDEC-259'].status -cne 'Cancelled' -or $state['FDEC-260'].status -cne 'Done' -or
    $after.paths -cnotcontains (Join-Path $Root $cancelPath) -or
    $before.paths -ccontains (Join-Path $Root $eventPath)) {
    throw 'Published current and historical D003 projections disagree'
}

$temp = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\','/')
$fixture = Join-Path $temp ("fdec322-" + [guid]::NewGuid().ToString('N'))
if ([IO.Path]::GetDirectoryName($fixture) -cne $temp -or (Test-Path -LiteralPath $fixture)) {
    throw 'Unsafe fixture path'
}
git -C $Root worktree add --quiet --detach $fixture $claim
if ($LASTEXITCODE -ne 0) { throw 'Cannot create disposable Git fixture' }
$fixtureEvent = Join-Path $fixture $eventPath
$otherEvent = Join-Path $fixture "$epicPath/events/20261213T222352Z-fixture-added-fdec999.md"
$otherDirectory = Join-Path $fixture 'Tasks/items/governance/FDEC-999-fixture-cancellation'
$otherSpec = Join-Path $otherDirectory 'TASK.md'
$otherEvents = Join-Path $otherDirectory 'events'
$otherCancellation = Join-Path $otherEvents '20261213T222352Z-fixture-cancelled.md'
$cancel = Join-Path $fixture $cancelPath
$originalCancellation = [IO.File]::ReadAllBytes($cancel)
try {
    [IO.File]::Copy((Join-Path $Root $eventPath),$fixtureEvent)
    $event = Envelope $fixtureEvent
    $target = @{id='FDEC-EPIC-D003';members=$before.members}
    $declaration = [IO.File]::ReadAllBytes($fixtureEvent)
    [IO.File]::WriteAllText($fixtureEvent,$event.text.Replace('new_task_id: FDEC-260','new_task_id: FDEC-261'))
    Assert-Rejected { Resolve-D003MembershipRecovery $fixture $claim $target $event } 'Invalid or duplicate D003 membership recovery declaration'
    [IO.File]::WriteAllBytes($fixtureEvent,$declaration)
    $preclaim = git -C $fixture rev-parse "$claim^"
    if ($LASTEXITCODE -ne 0) { throw 'Cannot resolve fixture predecessor' }
    Assert-Rejected { Resolve-D003MembershipRecovery $fixture $preclaim $target $event } 'D003 membership recovery lacks published ancestry'
    [IO.File]::AppendAllText($cancel,"`nChanged fixture cancellation.`n")
    Assert-Rejected { Resolve-D003MembershipRecovery $fixture $claim $target $event } "D003 membership recovery history changed: $cancelPath"
    [IO.File]::WriteAllBytes($cancel,$originalCancellation)
    Assert-Rejected { Apply-D003MembershipRecovery @('FDEC-259','FDEC-260','FDEC-260') } 'D003 membership recovery requires one original and one existing replacement'
    Assert-Rejected { Apply-D003MembershipRecovery @('FDEC-259') } 'D003 membership recovery requires one original and one existing replacement'
    Resolve-D003MembershipRecovery $fixture $claim $target $event
    Assert-Rejected { Resolve-D003MembershipRecovery $fixture $claim $target $event } 'Invalid or duplicate D003 membership recovery declaration'

    [IO.Directory]::CreateDirectory($otherEvents) > $null
    $template = [IO.File]::ReadAllText((Join-Path $fixture 'Tasks/items/governance/FDEC-322-restore-d003-replacement-membership/TASK.md'))
    [IO.File]::WriteAllText($otherSpec,$template.Replace('FDEC-322','FDEC-999').Replace('epic_id: FDEC-EPIC-S001','epic_id: FDEC-EPIC-D003'))
    $addition = $event.text.Replace('membership-recovered','membership-added').Replace((Epic-Field $event.front 'event_id'),[guid]::NewGuid().ToString())
    $front = $addition -replace '(?s)\r?\ncorrection_id:.*$',''
    [IO.File]::WriteAllText($otherEvent,$front + "`n---`n`nAdd FDEC-999 as an unrelated cancelled fixture member.`n")
    $cancellation = @"
---
schema: fdtasks-event/v3
event_id: $([guid]::NewGuid())
task_id: FDEC-999
event_type: status-changed
created_at: 2026-12-13T22:23:52Z
actor: fixture
base_revision: "$claim"
server_revision: null
replacement_id: FDEC-260
---

Planned -> Cancelled. Unrelated fixture cancellation.
"@
    [IO.File]::WriteAllText($otherCancellation,$cancellation + "`n")
    $fixtureState = & $validator -Root $fixture -AsObject
    if ($fixtureState['FDEC-999'].status -cne 'Cancelled' -or
        $fixtureState['FDEC-EPIC-D003'].members -cnotcontains 'FDEC-999' -or
        (Epic-Snapshot $fixtureState['FDEC-EPIC-D003'] $cutoff).members -cnotcontains 'FDEC-999') {
        throw 'Ordinary cancelled membership was suppressed'
    }
    Write-Output 'PASS: current and historical membership, exact replacement identity, negative declarations and ordinary cancellation'
} finally {
    [IO.File]::WriteAllBytes($cancel,$originalCancellation)
    foreach ($path in @($otherSpec,$otherCancellation,$otherEvent,$fixtureEvent)) { [IO.File]::Delete($path) }
    if ([IO.Directory]::Exists($otherEvents)) { [IO.Directory]::Delete($otherEvents) }
    if ([IO.Directory]::Exists($otherDirectory)) { [IO.Directory]::Delete($otherDirectory) }
    git -C $Root worktree remove $fixture
    if ($LASTEXITCODE -ne 0) { throw "Cannot remove disposable Git fixture: $fixture" }
}
