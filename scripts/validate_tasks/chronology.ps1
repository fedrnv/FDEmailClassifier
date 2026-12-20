. "$PSScriptRoot/developer-adoption.ps1"

function Get-ChronologyGitOutput([string]$Root, [string[]]$Arguments) {
    $result = @(git --no-replace-objects -C $Root -c core.quotepath=false @Arguments)
    if ($LASTEXITCODE -ne 0) { throw "Cannot inspect task chronology: git $($Arguments[0])" }
    return $result
}

function Get-ChronologyFirstParent([string]$Root, [string]$Head) {
    $history = [Collections.Generic.Dictionary[string, int]]::new([StringComparer]::Ordinal)
    foreach ($commit in (Get-ChronologyGitOutput $Root @('rev-list', '--first-parent', '--reverse', $Head))) {
        $history.Add($commit, $history.Count)
    }
    return $history
}

function Get-AcceptedChronologyRecovery([string]$Root, [string]$Head, $FirstParent) {
    $commit = '945153e69dd53fed0cc45b6d4fe43489f1314095'
    $baseline = '17a010b2b8d0f390a6c98777110a008311e21773'
    $authority = @{
        path = 'Tasks/items/governance/FDEC-339-recover-accepted-chronology/evidence/owner-chronology-recovery-v1.json'
        mode = '100644'
        blob = 'dee9eff34f33289202decf66352dc76777d6577f'
        sha256 = '517d5e187dd4c32df8e05e26609e37ac12cf23b6f84b2afe3a74892fc0e2f182'
    }
    $exceptions = [Collections.Generic.Dictionary[string, object]]::new([StringComparer]::Ordinal)
    $authorityRoot = $Root
    $authorityHead = $Head
    $authorityHistory = $FirstParent
    if (!$FirstParent.ContainsKey($commit)) {
        if ($FirstParent.ContainsKey($baseline) -or (Test-Path -LiteralPath (Join-Path $Root $authority.path))) {
            throw 'FDEC-339 recovery authority is missing from first-parent publication history'
        }
        # A current tracked reader may replay a historical Git checkout. Its
        # exact published authority stays in the reader's own checkout, while
        # each exception still requires the target's own first-parent source.
        $authorityRoot = [IO.Path]::GetFullPath("$PSScriptRoot/../..")
        if ($authorityRoot -eq $Root) { return $exceptions }
        $authorityHead = Get-ChronologyGitOutput $authorityRoot @('rev-parse', '--verify', 'HEAD')
        $authorityHistory = Get-ChronologyFirstParent $authorityRoot $authorityHead
        if (!$authorityHistory.ContainsKey($commit)) { return $exceptions }
        $reader = 'scripts/validate_tasks/chronology.ps1'
        $index = Get-ChronologyGitOutput $authorityRoot @('ls-files', '--stage', '--', $reader)
        $readerBlob = Get-ChronologyGitOutput $authorityRoot @('hash-object', "--path=$reader", '--', $reader)
        if ($index -cne "100644 $readerBlob 0`t$reader") { throw 'FDEC-339 historical replay requires the tracked current reader' }
    }

    $decision = Assert-PublishedRecoveryFile $authorityRoot $authorityHead $commit $authority -ReadText -Correction FDEC-339 | ConvertFrom-Json
    if ($decision.schema -cne 'fdec-chronology-recovery/v1' -or $decision.correction_id -cne 'FDEC-339' -or
        $decision.accepted_baseline -cne $baseline -or !$authorityHistory.ContainsKey($baseline) -or $decision.exceptions.Count -ne 8) {
        throw 'Invalid FDEC-339 recovery authority'
    }
    $verified = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    $position = -1
    $previousPath = ''
    foreach ($pair in $decision.exceptions) {
        foreach ($identity in $pair.definition, $pair.event) {
            if (!$authorityHistory.ContainsKey($identity.publication) -or
                $authorityHistory[$identity.publication] -gt $authorityHistory[$baseline]) {
                throw "FDEC-339 recovery source is outside the accepted publication history: $($identity.path)"
            }
            if (!$FirstParent.ContainsKey($identity.publication)) {
                if ((Get-ChronologyGitOutput $Root @('ls-tree', $Head, '--', $identity.path)) -or
                    (Test-Path -LiteralPath (Join-Path $Root $identity.path))) {
                    throw "FDEC-339 recovery identity lacks its first-parent publication: $($identity.path)"
                }
                continue
            }
            if ($verified.Add($identity.path)) {
                $parent = Get-ChronologyGitOutput $Root @('rev-parse', '--verify', "$($identity.publication)^1")
                $priorEntry = @(Get-ChronologyGitOutput $Root @('ls-tree', $parent, '--', $identity.path))
                if ($parent -cne $identity.publication_parent -or $priorEntry.Count) {
                    throw "FDEC-339 recovery source is not the first publication: $($identity.path)"
                }
                Assert-PublishedRecoveryFile $Root $Head $identity.publication $identity -Correction FDEC-339
            }
        }
        $eventPosition = $authorityHistory[$pair.event.publication]
        if ($authorityHistory[$pair.definition.publication] -gt $eventPosition -or $eventPosition -lt $position -or
            ($eventPosition -eq $position -and [string]::CompareOrdinal($pair.event.path, $previousPath) -le 0)) {
            throw "FDEC-339 recovery publication order differs: $($pair.event.path)"
        }
        $position = $eventPosition
        $previousPath = $pair.event.path
        if ($FirstParent.ContainsKey($pair.event.publication) -and $FirstParent.ContainsKey($pair.definition.publication)) {
            $exceptions.Add($pair.event.path, $pair)
        }
    }
    return $exceptions
}

function Read-ChronologyUtc([string]$Timestamp, [bool]$Historical, [DateTimeOffset]$Limit, [string]$Path) {
    $format = "yyyy-MM-dd'T'HH:mm:ss'Z'"
    $pattern = '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$'
    if ($Historical) {
        # Only already accepted pre-recovery records retain legacy fractional UTC
        # and exact double-quoted timestamps (FDEC-102).
        if ($Timestamp -cmatch '^"[^"]+"$') { $Timestamp = $Timestamp.Substring(1, $Timestamp.Length - 2) }
        if ($Timestamp.Contains('.')) { $format = "yyyy-MM-dd'T'HH:mm:ss.FFFFFFF'Z'" }
        $pattern = '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,7})?Z$'
    }
    $date = [DateTimeOffset]::MinValue
    $style = [Globalization.DateTimeStyles]::AssumeUniversal
    if ($Timestamp -cnotmatch $pattern -or
        ![DateTimeOffset]::TryParseExact($Timestamp, $format, [Globalization.CultureInfo]::InvariantCulture, $style, [ref]$date)) {
        throw "Invalid task chronology timestamp: $Path"
    }
    if ($date -gt $Limit) { throw "Task chronology timestamp exceeds trusted UTC tolerance: $Path" }
    return $date
}

# The repository reader (and its admission callers) and local version publication
# can validate the same clean Git baseline and prospective checkout with this
# entrypoint. A caller may inject its invocation clock for deterministic testing.
function Assert-TaskChronology {
    param(
        [Parameter(Mandatory)][string]$Root,
        [string]$ExpectedHead,
        [DateTimeOffset]$UtcNow = [DateTimeOffset]::UtcNow
    )
    $Root = [IO.Path]::GetFullPath($Root).TrimEnd('\','/')
    $head = Get-ChronologyGitOutput $Root @('rev-parse', '--verify', 'HEAD')
    if ($ExpectedHead -and $head -cne $ExpectedHead) { throw 'Task chronology Git baseline changed' }
    $limit = $UtcNow.AddSeconds(120)
    $streams = @('Tasks/items', 'Tasks/epics')
    $recordPath = '^Tasks/(?:items|epics)/(?:[^/]+/)+(?:TASK\.md|EPIC\.md|events/[^/]+\.md|evidence/.+\.(?:md|json))$'
    $firstParent = Get-ChronologyFirstParent $Root $head
    $exceptions = Get-AcceptedChronologyRecovery $Root $head $firstParent
    $historicalBase = '945153e69dd53fed0cc45b6d4fe43489f1314095'
    $accepted = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
    foreach ($path in (Get-ChronologyGitOutput $Root (@('ls-tree', '-r', '--name-only', $head, '--') + $streams))) {
        if ($path.StartsWith('"') -or ($path -imatch $recordPath -and $path -cnotmatch $recordPath)) {
            throw "Unsupported task chronology path encoding or case: $path"
        }
        if ($path -cmatch $recordPath) { $null = $accepted.Add($path) }
    }
    $historical = $accepted
    if ($firstParent.ContainsKey($historicalBase) -and $head -cne $historicalBase) {
        $historical = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
        foreach ($path in (Get-ChronologyGitOutput $Root (@('ls-tree', '-r', '--name-only', $historicalBase, '--') + $streams))) {
            if ($path -cmatch $recordPath) { $null = $historical.Add($path) }
        }
    }

    # Validate additions as they will publish. In particular, prevent good
    # unstaged bytes from masking a stale or malformed staged event.
    $diff = @('diff', '--name-status', '--no-renames')
    $staged = @(Get-ChronologyGitOutput $Root ($diff + @('--cached', $head, '--') + $streams))
    $unstaged = @(Get-ChronologyGitOutput $Root ($diff + '--' + $streams))
    foreach ($change in $staged + $unstaged) {
        $status, $path = $change -split "`t", 2
        if ($path.StartsWith('"') -or ($path -imatch $recordPath -and $path -cnotmatch $recordPath)) {
            throw "Unsupported task chronology path encoding or case: $path"
        }
        if ($path -cnotmatch $recordPath) { continue }
        if ($status -cne 'A' -or $change -cin $unstaged) {
            throw "Immutable record changed or chronology candidate differs from the index: $path"
        }
        $index = Get-ChronologyGitOutput $Root @('ls-files', '--stage', '--', ":(literal)$path")
        $blob = Get-ChronologyGitOutput $Root @('hash-object', "--path=$path", '--', $path)
        if ($index -cnotmatch "^100(644|755) $blob 0`t$([regex]::Escape($path))$") {
            throw "Task chronology candidate differs from the index: $path"
        }
    }

    $rejected = @(Get-RejectedFdec051Submissions $Root $head)
    $definitions = @{}
    $epics = @{}
    $timed = [Collections.Generic.List[object]]::new()
    foreach ($file in (Get-ChildItem -LiteralPath ($streams | ForEach-Object { Join-Path $Root $_ }) -Recurse -File)) {
        $path = $file.FullName.Substring($Root.Length + 1).Replace('\', '/')
        if ($path -imatch $recordPath -and $path -cnotmatch $recordPath) {
            throw "Unsupported task chronology path case: $path"
        }
        if ($path -cnotmatch $recordPath -or $file.FullName -cin $rejected) { continue }
        if ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unsupported task chronology reparse point: $path" }

        $text = [IO.File]::ReadAllText($file.FullName)
        $isEvidence = $path.Contains('/evidence/')
        $isDefinition = !$isEvidence -and !$path.Contains('/events/')
        $envelopeMatch = [regex]::Match($text, '\A(?:\uFEFF)?---\r?\n(.*?)\r?\n---\r?\n', 'Singleline')
        if (!$isEvidence -and !$envelopeMatch.Success) { throw "Invalid envelope: $($file.FullName)" }
        $front = $envelopeMatch.Groups[1].Value
        if ($isEvidence -and $file.Extension -ceq '.json') {
            # Ordinary proof and result JSON files have independent schemas.
            if ($text -cnotmatch '"schema"\s*:\s*"fdtasks-evidence/v[0-9]+"') { continue }
            $envelope = $text | ConvertFrom-Json
            if ($envelope.schema -cnotmatch '^fdtasks-evidence/v[0-9]+$') { throw "Invalid chronology evidence envelope: $path" }
            $stamp = $envelope.created_at
        } else {
            $fields = [regex]::Matches($front, '(?m)^created_at:([^\r\n]*)\r?$')
            if ($isEvidence -and !$fields.Count -and $front -cnotmatch '(?m)^schema: fdtasks-evidence/v[0-9]+\r?$') { continue }
            if ($fields.Count -ne 1 -or !$fields[0].Groups[1].Value.StartsWith(' ')) {
                throw "Missing or ambiguous task chronology timestamp: $path"
            }
            $stamp = $fields[0].Groups[1].Value.Substring(1)
        }
        $date = Read-ChronologyUtc $stamp ($accepted.Contains($path) -and $historical.Contains($path)) $limit $path
        if (!$isEvidence -and !$accepted.Contains($path) -and $date -gt $UtcNow -and
            $front -cmatch '(?m)^event_type: readiness-accepted\r?$') {
            throw "Task chronology readiness is dated after trusted UTC: $path"
        }
        if ($isDefinition) {
            $stream = $path.Substring(0, $path.LastIndexOf('/'))
            $entry = @{ path=$path; date=$date; latest=$date; stamp=$stamp }
            $definitions.Add($stream, $entry)
            if ($file.Name -ceq 'EPIC.md') {
                $id = [regex]::Match($front, '(?m)^id: ([^\r\n]+)').Groups[1].Value
                $epics.Add($id, $entry)
            } else {
                $entry.parent = [regex]::Match($front, '(?m)^epic_id: ([^\r\n]+)').Groups[1].Value
            }
        } else {
            $stream = $path.Substring(0, $path.IndexOf($(if ($isEvidence) { '/evidence/' } else { '/events/' })))
            $timed.Add(@{ path=$path; date=$date; stamp=$stamp; stream=$stream; evidence=$isEvidence })
        }
    }

    foreach ($entry in $definitions.Values) {
        if ($entry.parent -and (!$epics.ContainsKey($entry.parent) -or $entry.date -lt $epics[$entry.parent].date)) {
            throw "Task chronology definition precedes its parent Epic or parent is missing: $($entry.path)"
        }
    }
    foreach ($entry in $timed) {
        $definition = $definitions[$entry.stream]
        if (!$definition) { throw "Task chronology stream definition missing: $($entry.path)" }
        if ($entry.date -lt $definition.date) {
            $bound = $null
            if (!$exceptions.TryGetValue($entry.path, [ref]$bound) -or
                $bound.definition.path -cne $definition.path -or $bound.definition.created_at -cne $definition.stamp -or
                $bound.event.created_at -cne $entry.stamp) {
                throw "Task chronology record precedes its definition: $($entry.path)"
            }
        }
        if (!$entry.evidence -and $accepted.Contains($entry.path) -and $entry.date -gt $definition.latest) {
            $definition.latest = $entry.date
        }
    }
    foreach ($entry in $timed) {
        if ($accepted.Contains($entry.path)) { continue }
        $latest = $definitions[$entry.stream].latest
        if ($latest -gt $UtcNow -and $accepted.Contains($definitions[$entry.stream].path)) {
            throw "Task chronology awaits the accepted stream timestamp: $($entry.path)"
        }
        if ($entry.date -lt $latest) {
            throw "Task chronology record precedes the latest accepted stream entry: $($entry.path)"
        }
    }
}
