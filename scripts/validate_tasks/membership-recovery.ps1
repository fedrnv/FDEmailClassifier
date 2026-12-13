# FDEC-322 resolves one published, replacement-first cancellation.
function Apply-D003MembershipRecovery($Members) {
    if (@($Members | Where-Object { $_ -ceq 'FDEC-259' }).Count -ne 1 -or
        @($Members | Where-Object { $_ -ceq 'FDEC-260' }).Count -ne 1) {
        throw 'D003 membership recovery requires one original and one existing replacement'
    }
    return @($Members | Where-Object { $_ -cne 'FDEC-259' })
}

function Resolve-D003MembershipRecovery([string]$Root, [string]$Head, $Epic, $Event) {
    $claim = '6ed69e892c5859494142575f4b2d8b3f3e47cc21'
    $publication = '941c982bdbe60850621868e028fbc333f981b0d2'
    $epicPath = 'Tasks/epics/FDEC-EPIC-D003'
    $eventPath = "$epicPath/events/20261213T222352Z-FDEC-322-membership-recovered.md"
    if ($Epic.id -cne 'FDEC-EPIC-D003' -or $Epic.membership_recovery -or
        $Event.path -cne (Join-Path $Root $eventPath) -or
        (Get-IdentityHash $Event.path) -cne '669dd3503d91a16b5e37286fbfaf60c72e8320b85eded420682be8ddf4b1d48d') {
        throw 'Invalid or duplicate D003 membership recovery declaration'
    }
    Dependency-NoLinks $Root $Event.path
    foreach ($ancestor in @($claim,$publication)) {
        & git -C $Root merge-base --is-ancestor $ancestor $Head
        if ($LASTEXITCODE -ne 0) { throw 'D003 membership recovery lacks published ancestry' }
    }
    $old = 'Tasks/items/ai/FDEC-259-private-pilot-decision-package'
    $replacement = 'Tasks/items/ai/FDEC-260-private-pilot-decision-package'
    $cancel = "$old/events/20261204T214110000Z-codex-superseded.md"
    $done = "$replacement/events/20261204T222650000Z-codex-done.md"
    $paths = @(
        "$old/TASK.md"
        $cancel
        "$replacement/TASK.md"
        $done
        "$epicPath/events/20261204T214000000Z-codex-membership-added-fdec259.md"
        "$epicPath/events/20261204T214040000Z-codex-membership-added-fdec260.md"
    )
    $bindings = @(foreach ($path in $paths) {
        $absolute = Join-Path $Root $path
        Dependency-NoLinks $Root $absolute
        $published = @(Epic-GitOutput $Root @('ls-tree',$publication,'--',$path))
        $current = @(Epic-GitOutput $Root @('ls-tree',$Head,'--',$path))
        if ($published.Count -ne 1 -or $published[0] -cnotmatch '^100644 blob ([a-f0-9]{40})\t' -or
            $current.Count -ne 1 -or $current[0] -cne $published[0] -or !(Test-Path -LiteralPath $absolute -PathType Leaf)) {
            throw "D003 membership recovery history changed: $path"
        }
        $publishedBlob = $Matches[1]
        $workingBlob = @(Epic-GitOutput $Root @('hash-object',"--path=$path",$absolute))
        if ($workingBlob.Count -ne 1 -or $workingBlob[0] -cne $publishedBlob) {
            throw "D003 membership recovery history changed: $path"
        }
        $absolute
    })
    $Epic.members = @(Apply-D003MembershipRecovery $Epic.members)
    $Epic.membership_recovery = @{
        path = $Event.path
        bindings = $bindings
        original_paths = @((Join-Path $Root "$old/TASK.md"),(Join-Path $Root $cancel))
        replacement_done = Join-Path $Root $done
    }
}

function Assert-D003MembershipRecovery($Records) {
    $epic = $Records['FDEC-EPIC-D003']
    $recovery = $epic.membership_recovery
    $correction = $Records['FDEC-322']
    if (!$recovery) {
        if ($correction.status -ceq 'Done') { throw 'Missing verified D003 membership recovery' }
        return
    }
    $original = $Records['FDEC-259']
    $replacement = $Records['FDEC-260']
    if ($correction.parent -cne 'FDEC-EPIC-S001' -or $correction.status -cnotin @('InProgress','Done') -or
        (Field $correction.front 'type') -cne 'Correction' -or
        $original.parent -cne $epic.id -or $original.status -cne 'Cancelled' -or
        $original.state_paths.Count -ne 2 -or
        @(Compare-Object $original.state_paths $recovery.original_paths -CaseSensitive).Count -or
        $replacement.parent -cne $epic.id -or $replacement.status -cne 'Done' -or
        $replacement.closure_history[0].path -cne $recovery.replacement_done -or
        $epic.members -ccontains 'FDEC-259' -or
        @($epic.members | Where-Object { $_ -ceq 'FDEC-260' }).Count -ne 1) {
        throw 'D003 membership recovery does not match the published cancellation and replacement'
    }
}
