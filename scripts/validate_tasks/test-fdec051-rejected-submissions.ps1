param([string]$Root = (Resolve-Path "$PSScriptRoot/../..").Path)
$ErrorActionPreference = 'Stop'
$validator = Join-Path $PSScriptRoot 'repository.ps1'
. "$PSScriptRoot/developer-adoption.ps1"
. "$PSScriptRoot/readiness-events.ps1"

function Assert-RecoveryRejection([scriptblock]$Run, [string]$Expected) {
    try { $null = & $Run }
    catch {
        if ($_.Exception.Message -like $Expected) { return }
        throw
    }
    throw "Expected rejection: $Expected"
}

$head = 'e3bef89c66516fedf0509d61f5c97ad39445f113'
$publication = '1187c62ab0d0601c15d2f6484bbde299ca4fa92f'
$predecessor = 'ac9258c31ae83c3be54c732819edb6f1cd76c155'
$authority = 'Tasks/items/governance/FDEC-330-reject-malformed-fdec051-claim/evidence/owner-recovery-v1.json'
$common = git -C $Root rev-parse --path-format=absolute --git-common-dir
if ($LASTEXITCODE -ne 0) { throw 'Cannot locate managed fixture directory' }
$scratch = [IO.Path]::GetFullPath((Join-Path (Split-Path $common) 'local/worktrees'))
$fixture = Join-Path $scratch ("fdec330-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
if ([IO.Path]::GetDirectoryName($fixture) -cne $scratch -or (Test-Path -LiteralPath $fixture)) {
    throw 'Unsafe fixture path'
}
# Historical verification includes exact LF bytes in Git for a Python proof.
git -C $Root -c core.autocrlf=false worktree add --quiet --detach $fixture $head
if ($LASTEXITCODE -ne 0) { throw 'Cannot create disposable Git fixture' }
try {
    $current = & $validator -Root $fixture -AsObject
    if ($current['FDEC-051'].status -cne 'Planned' -or $current['FDEC-330'].status -cne 'InProgress') {
        throw 'Recovery granted unintended ownership or omitted its governing Correction'
    }
    $paths = @(Get-RejectedFdec051Submissions $fixture $head)
    if ($paths.Count -ne 2) { throw 'Expected two identity-checked rejected submissions' }
    $known = $paths[0]
    $original = [IO.File]::ReadAllBytes($known)
    $copy = Join-Path (Split-Path $known) '20261215T151340Z-copied-submission.md'
    [IO.File]::WriteAllBytes($copy, $original)
    Assert-RecoveryRejection { & $validator -Root $fixture -AsObject } '*Invalid envelope:*copied-submission.md'
    [IO.File]::Delete($copy)

    [IO.File]::AppendAllText($known, "Changed rejected submission.`n")
    Assert-RecoveryRejection { Get-RejectedFdec051Submissions $fixture $head } 'FDEC-330 recovery bytes changed:*'
    Assert-RecoveryRejection { & $validator -Root $fixture -AsObject } 'Immutable record changed:*'
    [IO.File]::WriteAllBytes($known, $original)

    $relative = $known.Substring($fixture.Length + 1).Replace('\', '/')
    git -C $fixture update-index --chmod=+x -- $relative
    if ($LASTEXITCODE -ne 0) { throw 'Cannot mutate fixture mode' }
    Assert-RecoveryRejection { Get-RejectedFdec051Submissions $fixture $head } 'FDEC-330 recovery identity changed in index:*'
    git -C $fixture update-index --chmod=-x -- $relative
    if ($LASTEXITCODE -ne 0) { throw 'Cannot restore fixture mode' }

    $authorityPath = Join-Path $fixture $authority
    $bytes = [IO.File]::ReadAllBytes($authorityPath)
    $text = [IO.File]::ReadAllText($authorityPath)
    $changed = $text.Replace('7193199ca08f2a7d751be41b13e6480c738853eb186b07352f28da8c574df0ab', ('0' * 64))
    if ($changed -ceq $text) { throw 'Fixture did not change a declared hash' }
    [IO.File]::WriteAllText($authorityPath, $changed)
    Assert-RecoveryRejection { Get-RejectedFdec051Submissions $fixture $head } 'FDEC-330 recovery bytes changed:*owner-recovery-v1.json'
    [IO.File]::Delete($authorityPath)
    Assert-RecoveryRejection { Get-RejectedFdec051Submissions $fixture $head } 'FDEC-330 recovery file missing:*owner-recovery-v1.json'
    [IO.File]::WriteAllBytes($authorityPath, $bytes)

    $task = Split-Path (Split-Path $known)
    $date = [DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ')
    $ready = Join-Path $task 'evidence/fdec330-fixture-readiness.json'
    [IO.File]::WriteAllText($ready, '{}')
    $readyHash = Get-IdentityHash $ready
    $events = Join-Path $task 'events'
    foreach ($kind in 'readiness-accepted','status-changed') {
        $body = if ($kind -eq 'status-changed') { 'Planned -> InProgress.' } else { 'Fixture readiness acceptance.' }
        $extra = if ($kind -eq 'readiness-accepted') { 'readiness_file: evidence/fdec330-fixture-readiness.json' } else { 'owner: fixture' }
        $event = @(
            '---', 'schema: fdtasks-event/v3', "event_id: $([guid]::NewGuid())",
            'task_id: FDEC-051', "event_type: $kind", "created_at: $date", 'actor: fixture',
            "base_revision: $head", 'server_revision: null', "readiness_sha256: $readyHash",
            $extra, '---', '', $body, ''
        ) -join "`n"
        [IO.File]::WriteAllText((Join-Path $events "fdec330-fixture-$kind.md"), $event)
    }
    Assert-AcceptedReadiness $task 'FDEC-051' $ready
    $fresh = & $validator -Root $fixture -AsObject
    if ($fresh['FDEC-051'].status -cne 'InProgress' -or $fresh['FDEC-051'].state_paths.Count -ne ($current['FDEC-051'].state_paths.Count + 2)) {
        throw 'Fresh events did not use ordinary validation and replay'
    }
    [IO.File]::Delete($ready)
    [IO.File]::Delete((Join-Path $events 'fdec330-fixture-readiness-accepted.md'))
    [IO.File]::Delete((Join-Path $events 'fdec330-fixture-status-changed.md'))

    [IO.File]::AppendAllText($known, "Changed rejected submission.`n")
    git -C $fixture add -- $relative
    if ($LASTEXITCODE -ne 0) { throw 'Cannot stage changed fixture submission' }
    git -C $fixture -c user.name=Fixture -c user.email=fixture@example.invalid commit --quiet -m 'Change rejected fixture submission'
    if ($LASTEXITCODE -ne 0) { throw 'Cannot commit changed fixture submission' }
    $changedHead = git -C $fixture rev-parse HEAD
    Assert-RecoveryRejection { Get-RejectedFdec051Submissions $fixture $changedHead } 'FDEC-330 recovery identity changed in Git:*'

    git -C $fixture -c core.autocrlf=false checkout --quiet --detach $publication
    if ($LASTEXITCODE -ne 0) { throw 'Cannot check out rejected publication' }
    Assert-RecoveryRejection { & $validator -Root $fixture -AsObject } 'FDEC-330 recovery authority is not in published ancestry'
    git -C $fixture -c core.autocrlf=false checkout --quiet --detach $predecessor
    if ($LASTEXITCODE -ne 0) { throw 'Cannot check out pre-submission history' }
    $historical = & (Join-Path $fixture 'scripts/validate_tasks/repository.ps1') -Root $fixture -AsObject
    if ($current.Count -ne $historical.Count + 1) { throw 'Unexpected record catalog changes' }
    foreach ($id in $historical.Keys) {
        $before = $historical[$id]
        $after = $current[$id]
        $members = @($before.members)
        $state = @($before.state_paths | ForEach-Object { Split-Path $_ -Leaf })
        if ($id -ceq 'FDEC-EPIC-S001') {
            $members += 'FDEC-330'
            $state += '20261215T152000Z-FDEC-330-member-added.md'
        }
        $currentState = @($after.state_paths | ForEach-Object { Split-Path $_ -Leaf })
        if ($before.status -cne $after.status -or ($before.dependencies -join ',') -cne ($after.dependencies -join ',') -or
            ($members -join ',') -cne ($after.members -join ',') -or
            ($state -join ',') -cne ($currentState -join ',') -or
            $before.closure_history.Count -ne $after.closure_history.Count) {
            throw "Existing state differs from pre-submission history: $id"
        }
    }
    Write-Output 'PASS: historical projection, exact rejected identities, authority, mode, copy rejection and fresh-event validation'
} finally {
    git -C $Root worktree remove --force $fixture
    if ($LASTEXITCODE -ne 0) { throw "Cannot remove disposable Git fixture: $fixture" }
}
