param(
    [string]$Root = (Resolve-Path "$PSScriptRoot/../..").Path,
    [switch]$SkipProjection
)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/chronology.ps1"
. "$PSScriptRoot/readiness-events.ps1"

function Reject-Chronology([scriptblock]$Run, [string]$Expected) {
    try { & $Run }
    catch {
        if ($_.Exception.Message -like $Expected) { return }
        throw
    }
    throw "Expected task chronology rejection: $Expected"
}

function Assert-FixtureChronology([DateTimeOffset]$UtcNow = $clock) {
    Assert-TaskChronology -Root $fixture -ExpectedHead $baseline -UtcNow $UtcNow
}

function Write-FixtureEvent([string]$Date, [string]$Kind = 'status-changed') {
    $text = @(
        '---', 'schema: fdtasks-event/v3', 'event_id: fdec339-fixture-event',
        'task_id: FDEC-339', "event_type: $Kind", "created_at: $Date",
        'actor: fixture', "base_revision: $baseline", 'server_revision: null', '---', '', 'Fixture.', ''
    ) -join "`n"
    [IO.File]::WriteAllText($event, $text)
}

function Restore-FixtureBytes([string]$Path, [scriptblock]$Mutation) {
    $bytes = [IO.File]::ReadAllBytes($Path)
    try { & $Mutation } finally { [IO.File]::WriteAllBytes($Path, $bytes) }
}

$baseline = '945153e69dd53fed0cc45b6d4fe43489f1314095'
$beforeRecovery = '17a010b2b8d0f390a6c98777110a008311e21773'
$clock = [DateTimeOffset]::Parse('2026-12-20T13:00:00Z', [Globalization.CultureInfo]::InvariantCulture)
$sharedGit = Get-ChronologyGitOutput $Root @('rev-parse', '--path-format=absolute', '--git-common-dir')
$scratch = [IO.Path]::GetFullPath((Join-Path (Split-Path $sharedGit) 'local/worktrees'))
$fixture = Join-Path $scratch ('fdec339-check-' + [guid]::NewGuid().ToString('N').Substring(0, 8))
if ([IO.Path]::GetDirectoryName($fixture) -cne $scratch -or (Test-Path -LiteralPath $fixture)) {
    throw 'Unsafe chronology fixture path'
}
$null = Get-ChronologyGitOutput $Root @('-c', 'core.autocrlf=false', 'worktree', 'add', '--quiet', '--detach', $fixture, $baseline)
$task = 'Tasks/items/governance/FDEC-339-recover-accepted-chronology'
$authorityPath = Join-Path $fixture "$task/evidence/owner-chronology-recovery-v1.json"
$original = (Get-Content -LiteralPath $authorityPath -Raw -Encoding UTF8 | ConvertFrom-Json).exceptions[0]
$event = Join-Path $fixture "$task/events/fixture-chronology.md"
$copied = Join-Path $fixture ((Split-Path $original.event.path).Replace('\', '/') + '/fixture-copy.md')
$proof = Join-Path $fixture "$task/evidence/fixture-chronology.md"
$newLegacyRelative = 'Tasks/items/quality/FDEC-078-bind-readiness-to-accepted-events/events/fixture-legacy-new.md'
$newLegacy = Join-Path $fixture $newLegacyRelative
$quotedRelative = 'Tasks/epics/FDEC-EPIC-S001/events/20261121-FDEC-102-member-added.md'
$quoted = Join-Path $fixture $quotedRelative
$newTaskDirectory = Join-Path $fixture 'Tasks/items/governance/FDEC-999-fixture-chronology'
$newTask = Join-Path $newTaskDirectory 'TASK.md'
$generatedReadiness = $null
try {
    if (!$SkipProjection) {
        $before = & (Join-Path $fixture 'scripts/validate_tasks/repository.ps1') -Root $fixture -AsObject
        $after = & "$PSScriptRoot/repository.ps1" -Root $fixture -AsObject
        if ($before.Count -ne 221 -or $before.Count -ne $after.Count) { throw 'Chronology changed the catalog' }
        foreach ($id in $before.Keys) {
            $old = $before[$id]
            $new = $after[$id]
            if (!$new -or $old.status -cne $new.status -or
                ($old.dependencies -join ',') -cne ($new.dependencies -join ',') -or
                ($old.members -join ',') -cne ($new.members -join ',') -or
                ($old.state_paths -join ',') -cne ($new.state_paths -join ',') -or
                ($old.closure_history.path -join ',') -cne ($new.closure_history.path -join ',')) {
                throw "Chronology changed accepted state or effective replay: $id"
            }
        }

        Write-Output 'PASS: full catalog and effective replay match the accepted claim baseline'
    }
    $authority = [IO.File]::ReadAllBytes($authorityPath)
    Restore-FixtureBytes $authorityPath {
        # Git text normalization hides this alteration, while raw recovery identity must reject it.
        [IO.File]::WriteAllText($authorityPath, [Text.Encoding]::UTF8.GetString($authority).Replace("`n", "`r`n"))
        Reject-Chronology { Assert-FixtureChronology } 'FDEC-339 recovery bytes changed:*owner-chronology-recovery-v1.json'
    }
    Restore-FixtureBytes $authorityPath {
        [IO.File]::Delete($authorityPath)
        Reject-Chronology { Assert-FixtureChronology } 'FDEC-339 recovery file missing:*owner-chronology-recovery-v1.json'
    }
    $originalPath = Join-Path $fixture $original.definition.path
    Restore-FixtureBytes $originalPath {
        [IO.File]::AppendAllText($originalPath, ' altered')
        Reject-Chronology { Assert-FixtureChronology } 'FDEC-339 recovery bytes changed:*TASK.md'
    }
    $null = Get-ChronologyGitOutput $fixture @('update-index', '--chmod=+x', '--', $original.event.path)
    try {
        Reject-Chronology { Assert-FixtureChronology } 'FDEC-339 recovery identity changed in index:*'
    } finally {
        $null = Get-ChronologyGitOutput $fixture @('update-index', '--chmod=-x', '--', $original.event.path)
    }
    [IO.File]::Copy((Join-Path $fixture $original.event.path), $copied)
    Reject-Chronology { Assert-FixtureChronology } 'Task chronology record precedes its definition:*fixture-copy.md'
    [IO.File]::Delete($copied)

    Write-Output 'PASS: raw recovery bytes, index mode and copied event rejection'
    Write-FixtureEvent '2026-11-31T12:00:00Z'
    Reject-Chronology { & "$PSScriptRoot/repository.ps1" -Root $fixture } 'Invalid task chronology timestamp:*fixture-chronology.md'
    Reject-Chronology { & "$PSScriptRoot/admission.ps1" -Root $fixture } 'Accepted baseline changed or missing: DEVELOPMENT.md'
    Write-FixtureEvent '2026-12-20T12:50:00.001Z'
    Reject-Chronology { Assert-FixtureChronology } 'Invalid task chronology timestamp:*'
    Write-FixtureEvent '2026-12-20T12:50:00+00:00'
    Reject-Chronology { Assert-FixtureChronology } 'Invalid task chronology timestamp:*'
    Write-FixtureEvent '2026-12-20T12:41:42Z'
    Reject-Chronology { Assert-FixtureChronology } 'Task chronology record precedes the latest accepted stream entry:*'
    Write-FixtureEvent '2026-12-20T12:41:43Z'
    Assert-FixtureChronology
    Reject-Chronology {
        Assert-FixtureChronology -UtcNow ([DateTimeOffset]::Parse('2026-12-20T12:41:42Z'))
    } 'Task chronology awaits the accepted stream timestamp:*'
    Assert-FixtureChronology -UtcNow ([DateTimeOffset]::Parse('2026-12-20T12:41:43Z'))
    Write-FixtureEvent '2026-12-20T13:00:01Z' readiness-accepted
    Reject-Chronology { Assert-FixtureChronology } 'Task chronology readiness is dated after trusted UTC:*'
    Write-FixtureEvent '2026-12-20T13:02:01Z'
    Reject-Chronology { Assert-FixtureChronology } 'Task chronology timestamp exceeds trusted UTC tolerance:*'
    Assert-FixtureChronology -UtcNow ($clock.AddSeconds(1))

    Write-FixtureEvent '2026-12-20T12:41:42Z'
    $relative = "$task/events/fixture-chronology.md"
    $null = Get-ChronologyGitOutput $fixture @('add', '--', $relative)
    try {
        Reject-Chronology { Assert-FixtureChronology } 'Task chronology record precedes the latest accepted stream entry:*'
        Write-FixtureEvent '2026-12-20T12:50:00Z'
        Reject-Chronology { Assert-FixtureChronology } '*chronology candidate differs from the index:*'
    } finally {
        $null = Get-ChronologyGitOutput $fixture @('restore', '--staged', '--', $relative)
        [IO.File]::Delete($event)
    }

    Write-Output 'PASS: direct publication date checks, native qualification boundary, clock tolerance and staged candidate'
    $null = [IO.Directory]::CreateDirectory($newTaskDirectory)
    [IO.File]::WriteAllText($newTask, "---`nid: FDEC-999`nschema: fdtasks-spec/v3`nepic_id: FDEC-EPIC-S001`ncreated_at: 2020-01-01T00:00:00Z`n---`n")
    Reject-Chronology { Assert-FixtureChronology } 'Task chronology definition precedes its parent Epic*'
    [IO.File]::Delete($newTask)
    [IO.Directory]::Delete($newTaskDirectory)

    [IO.File]::WriteAllText($proof, "---`nschema: fdtasks-evidence/v1`n---`n")
    Reject-Chronology { Assert-FixtureChronology } 'Missing or ambiguous task chronology timestamp:*fixture-chronology.md'
    [IO.File]::WriteAllText($proof, "---`nschema: fdtasks-evidence/v1`ncreated_at: 2020-01-01T00:00:00Z`n---`n")
    Reject-Chronology { Assert-FixtureChronology } 'Task chronology record precedes its definition:*fixture-chronology.md'
    [IO.File]::Delete($proof)

    Write-ReadinessAcceptance $fixture $task 'evidence/readiness-v1.json' fixture
    $generatedReadiness = (Get-ChildItem (Join-Path $fixture "$task/events") -Filter '*-fixture-readiness-accepted-*.md').FullName
    try {
        $created = Readiness-Field ([IO.File]::ReadAllText($generatedReadiness)) 'created_at'
        if ($created -cnotmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$') { throw 'Readiness authoring did not produce canonical UTC seconds' }
        Assert-TaskChronology -Root $fixture -ExpectedHead $baseline
    } finally { [IO.File]::Delete($generatedReadiness) }

    $null = Get-ChronologyGitOutput $fixture @('-c', 'core.autocrlf=false', 'checkout', '--quiet', '--detach', $beforeRecovery)
    $null = [IO.Directory]::CreateDirectory((Split-Path $authorityPath))
    try {
        [IO.File]::WriteAllBytes($authorityPath, $authority)
        Reject-Chronology { Assert-TaskChronology -Root $fixture -UtcNow $clock } 'FDEC-339 recovery authority is missing from first-parent publication history'
    } finally {
        [IO.File]::Delete($authorityPath)
        $null = Get-ChronologyGitOutput $fixture @('-c', 'core.autocrlf=false', 'checkout', '--quiet', '--detach', $baseline)
    }
    $historical = 'ac9258c31ae83c3be54c732819edb6f1cd76c155'
    $null = Get-ChronologyGitOutput $fixture @('-c', 'core.autocrlf=false', 'checkout', '--quiet', '--detach', $historical)
    try {
        # The reader is current and tracked. The target predates FDEC-339 but
        # already has the eight original first-parent publication sources.
        Assert-TaskChronology -Root $fixture -ExpectedHead $historical -UtcNow $clock
        [IO.File]::Copy((Join-Path $fixture $original.event.path), $copied)
        Reject-Chronology { Assert-TaskChronology -Root $fixture -UtcNow $clock } 'Task chronology record precedes its definition:*fixture-copy.md'
        [IO.File]::Delete($copied)

        $newLegacyEvent = @(
            '---', 'schema: fdtasks-event/v3', 'event_id: fdec339-fixture-legacy-new',
            'task_id: FDEC-078', 'event_type: readiness-accepted', 'created_at: 2026-12-20T12:50:00.001Z',
            'actor: fixture', "base_revision: $historical", 'server_revision: null', '---', '', 'Fixture.', ''
        ) -join "`n"
        [IO.File]::WriteAllText($newLegacy, $newLegacyEvent)
        Reject-Chronology { Assert-TaskChronology -Root $fixture -UtcNow $clock } 'Invalid task chronology timestamp:*fixture-legacy-new.md'
        $null = Get-ChronologyGitOutput $fixture @('add', '--', $newLegacyRelative)
        $null = Get-ChronologyGitOutput $fixture @(
            '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
            'commit', '--quiet', '-m', 'Commit new fractional timestamp on historical branch'
        )
        Reject-Chronology { Assert-TaskChronology -Root $fixture -UtcNow $clock } 'Invalid task chronology timestamp:*fixture-legacy-new.md'
        $null = Get-ChronologyGitOutput $fixture @('-c', 'core.autocrlf=false', 'checkout', '--quiet', '--detach', $historical)

        # A legacy checkout timestamp has to belong to the same HEAD, index and
        # working file Git identity, even when the checkout diff hides a change.
        $null = Get-ChronologyGitOutput $fixture @('update-index', '--assume-unchanged', '--', $quotedRelative)
        try {
            Restore-FixtureBytes $quoted {
                [IO.File]::AppendAllText($quoted, ' altered')
                Reject-Chronology { Assert-TaskChronology -Root $fixture -UtcNow $clock } 'Historical task chronology identity differs from the accepted Git entry:*FDEC-102-member-added.md'
            }
        } finally {
            $null = Get-ChronologyGitOutput $fixture @('update-index', '--no-assume-unchanged', '--', $quotedRelative)
        }
        $null = Get-ChronologyGitOutput $fixture @('update-index', '--chmod=+x', '--', $quotedRelative)
        $null = Get-ChronologyGitOutput $fixture @(
            '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
            'commit', '--quiet', '-m', 'Change accepted legacy record mode on historical branch'
        )
        Reject-Chronology { Assert-TaskChronology -Root $fixture -UtcNow $clock } 'Invalid task chronology timestamp:*FDEC-102-member-added.md'
        $null = Get-ChronologyGitOutput $fixture @('-c', 'core.autocrlf=false', 'checkout', '--quiet', '--detach', $historical)

        $quotedBytes = [IO.File]::ReadAllBytes($quoted)
        $quotedPublication = Get-ChronologyGitOutput $fixture @(
            'log', '--first-parent', '--diff-filter=A', '-1', '--format=%H', $historical, '--', $quotedRelative
        )
        $prior = Get-ChronologyGitOutput $fixture @('rev-parse', '--verify', "$quotedPublication^1")
        $null = Get-ChronologyGitOutput $fixture @('-c', 'core.autocrlf=false', 'checkout', '--quiet', '--detach', $prior)
        [IO.File]::WriteAllBytes($quoted, $quotedBytes)
        $null = Get-ChronologyGitOutput $fixture @('add', '--', $quotedRelative)
        $null = Get-ChronologyGitOutput $fixture @(
            '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
            'commit', '--quiet', '-m', 'Copy exact legacy record before its original first-parent publication'
        )
        Reject-Chronology { Assert-TaskChronology -Root $fixture -UtcNow $clock } 'Invalid task chronology timestamp:*FDEC-102-member-added.md'

        # A merge may carry the exact Git tree and source object through its
        # second parent. That does not make the record a first-parent publication.
        $publication = $original.event.publication
        $tree = Get-ChronologyGitOutput $fixture @('rev-parse', "$publication^{tree}")
        $mixed = Get-ChronologyGitOutput $fixture @(
            '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
            'commit-tree', $tree, '-p', $original.event.publication_parent, '-p', $publication, '-m', 'Mixed chronology fixture'
        )
        $null = Get-ChronologyGitOutput $fixture @('-c', 'core.autocrlf=false', 'checkout', '--quiet', '--detach', $mixed)
        Reject-Chronology { Assert-TaskChronology -Root $fixture -UtcNow $clock } 'FDEC-339 recovery identity lacks its first-parent publication:*'
    } finally {
        $null = Get-ChronologyGitOutput $fixture @('-c', 'core.autocrlf=false', 'checkout', '--quiet', '--detach', $baseline)
    }
    Write-Output 'PASS: exact recovery authority and first-parent identity, historical replay, canonical UTC, parent and stream order, native qualification boundary, and staged publication boundary'
} finally {
    foreach ($path in $event, $copied, $proof, $newTask, $newLegacy, $generatedReadiness) {
        if ($path -and [IO.File]::Exists($path)) { [IO.File]::Delete($path) }
    }
    if ([IO.Directory]::Exists($newTaskDirectory)) { [IO.Directory]::Delete($newTaskDirectory) }
    $null = Get-ChronologyGitOutput $Root @('worktree', 'remove', $fixture)
}
