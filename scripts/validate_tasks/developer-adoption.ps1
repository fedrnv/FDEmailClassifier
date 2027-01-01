# Read-only compatibility for exact accepted records. These identities do not
# qualify new claim or closure formats or activate the 5.7 native scheduler.
function Test-PublishedCompatibilityPath([string]$Root, [string]$Relative) {
    # Windows PowerShell may turn native stderr into a terminating error even
    # when redirected; a missing HEAD object is a normal negative result here.
    $previous = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        git -C $Root cat-file -e "HEAD:$Relative" 2>$null
        return ($LASTEXITCODE -eq 0)
    } finally { $ErrorActionPreference = $previous }
}

function Assert-PublishedRecoveryFile([string]$Root, [string]$Head, [string]$Publication, $Identity, [switch]$ReadText, [string]$Correction = 'FDEC-330') {
    $relative = $Identity.path
    $treeEntry = "$($Identity.mode) blob $($Identity.blob)`t$relative"
    foreach ($revision in $Publication, $Head) {
        $entry = git -C $Root ls-tree $revision -- $relative
        if ($LASTEXITCODE -ne 0 -or $entry -cne $treeEntry) {
            throw "$Correction recovery identity changed in Git: $relative"
        }
    }
    $entry = git -C $Root ls-files --stage -- $relative
    if ($LASTEXITCODE -ne 0 -or $entry -cne "$($Identity.mode) $($Identity.blob) 0`t$relative") {
        throw "$Correction recovery identity changed in index: $relative"
    }
    $path = Join-Path $Root $relative
    $file = Get-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
    if (!$file -or $file.PSIsContainer) { throw "$Correction recovery file missing: $relative" }
    for ($entry = $file; ; $entry = Get-Item -LiteralPath (Split-Path $entry.FullName) -Force) {
        if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "$Correction recovery path contains a reparse point: $relative"
        }
        if ($entry.FullName -eq $Root) { break }
    }
    $bytes = [IO.File]::ReadAllBytes($path)
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $actual = [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-', '').ToLowerInvariant() }
    finally { $sha.Dispose() }
    if ($actual -cne $Identity.sha256) {
        throw "$Correction recovery bytes changed: $relative"
    }
    if ($ReadText) { [Text.Encoding]::UTF8.GetString($bytes) }
}

# Apply the owner's one published rejection decision, with no change to the
# original files and no event, readiness decision or claim synthesized from them.
function Get-RejectedFdec051Submissions([string]$Root, [string]$Head) {
    $publication = '1187c62ab0d0601c15d2f6484bbde299ca4fa92f'
    $authorityCommit = 'e3bef89c66516fedf0509d61f5c97ad39445f113'
    $previous = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        git -C $Root merge-base --is-ancestor $publication $Head 2>$null
        if ($LASTEXITCODE -ne 0) { return }
        git -C $Root merge-base --is-ancestor $authorityCommit $Head 2>$null
        if ($LASTEXITCODE -ne 0) { throw 'FDEC-330 recovery authority is not in published ancestry' }
    } finally { $ErrorActionPreference = $previous }
    $authority = @{
        path = 'Tasks/items/governance/FDEC-330-reject-malformed-fdec051-claim/evidence/owner-recovery-v1.json'
        mode = '100644'
        blob = 'c4eb9509a616cc83734e63551a3da894c03df33c'
        sha256 = '309b9fce1d45b1621e3455ae07a9208fb6e1304f0f8fdd5a626f4584d3755367'
    }
    $decision = Assert-PublishedRecoveryFile $Root $Head $authorityCommit $authority -ReadText | ConvertFrom-Json
    $parent = git -C $Root rev-parse --verify "$publication^"
    if ($LASTEXITCODE -ne 0 -or $decision.source_commit -cne $publication -or $decision.source_parent -cne $parent) {
        throw 'FDEC-330 recovery source or parent differs'
    }
    foreach ($identity in $decision.rejected_submissions) {
        Assert-PublishedRecoveryFile $Root $Head $publication $identity
        Join-Path $Root $identity.path
    }
}

function Get-AcceptedDeveloperAdoption([string]$Root) {
    $item = 'Tasks/items/governance/FDEC-102-adopt-fdtasks-5-7'
    $membership = 'Tasks/epics/FDEC-EPIC-S001/events/20261121-FDEC-102-member-added.md'
    $request = 'Tasks/version-requests/20261121-FDEC-102-fdtasks57.json'
    $hashes = @{
        "$item/TASK.md" = 'a6cf805eb68ecba5ea4e3907c8b42eccda2a9d5da78c8e1d27efa8d975aaaebf'
        "$item/events/20261121-01-published-claim.md" = 'd907c912f6d1a8d3b1bb2960dbe1e2b04366fbacf615e4751138d3822def96ad'
        "$item/events/20261121-02-verified-done.md" = '2b8d0ab0d51ef9088a402f0e6d75e2b701c970f8df38fc48dda7eb2aa781e52e'
        "$item/evidence/20261121-closure.json" = '964a293084a4feb5a987f63f5de6a8d866519e1cd2f0165b3740aa1caaa77397'
        "$item/evidence/20261121-fdtasks57-verification.json" = '0476c136705e973a6ec2343e0864fe18c6c07134c910b3a8609ae5a00fe977e3'
        $membership = 'a8aa1a12b48642ca2b4b21ef71ee1c55612e5bfd101a2320017133191a86641a'
        $request = '0b1ddd8e4f5dd7e29bab9dcecf4d156f28fb82c5f9cecbdda033d53af5a390de'
    }
    foreach ($relative in $hashes.Keys) {
        $file = Join-Path $Root $relative
        if (!(Test-Path -LiteralPath $file -PathType Leaf) -or (Get-IdentityHash $file) -cne $hashes[$relative]) {
            throw "Accepted developer adoption identity changed: $relative"
        }
    }
    $accepted = @{
        (Join-Path $Root "$item/TASK.md") = 'atomicity'
        (Join-Path $Root "$item/events/20261121-01-published-claim.md") = 'status'
        (Join-Path $Root "$item/events/20261121-02-verified-done.md") = 'status'
        (Join-Path $Root $membership) = 'membership'
    }
    # FDEC-252: the published FDEC-022 claim and checkpoints used the 5.7
    # spelling. Translate only these immutable, identity-checked event bodies.
    $statusDirectory = 'Tasks/items/foundation/FDEC-022-local-gguf-backend/events'
    $statusHashes = @{
        '20261202T072929718Z-codex-status-changed-3e011a63.md' = 'f72a9074e99bcc78dc57ea2a6e0808de941533a8279133eaae488e8f0373f82a'
        '20261202T082744382Z-codex-status-changed-42de6e87.md' = '2ce1a9b042942c1a9379d47d315f79d552c041c3bbb0df7d80d9649b1e8efdd1'
        '20261202T085039756Z-codex-status-changed-6ec5d157.md' = '2cce88c11df45edcff3a1a1812ee3419427a8b0dceae74dceb1d04b04f4d5744'
        '20261202T085848626Z-codex-status-changed-d4b91c76.md' = 'cff9c46fd1985a8c73ef858622b9b2c98acd736746b3ddba28ba92e220ea8ccc'
        '20261202T090439846Z-codex-status-changed-08a3e77f.md' = 'd67a11e1ccaaea1d8f4dea511b885dfaabd4596dceb237416b0caedf4daa1727'
        '20261202T091820000Z-codex-status-changed-9319276c.md' = 'fc963994977f22c8325013e16594af49f39ba9e99cca9937ad02e6cf21f11d26'
        '20261202T093843000Z-codex-status-changed-91adc68b.md' = 'f9d174b28ed5da40133f84207d9a4eb415e90b0923b041e0106a938448e5d28c'
    }
    foreach ($name in $statusHashes.Keys) {
        $relative = "$statusDirectory/$name"
        $file = Join-Path $Root $relative
        if (!(Test-PublishedCompatibilityPath $Root $relative)) { throw "Accepted status event not in HEAD: $relative" }
        if (!(Test-Path -LiteralPath $file -PathType Leaf) -or (Get-IdentityHash $file) -cne $statusHashes[$name]) {
            throw "Accepted status event identity changed: $relative"
        }
        $accepted[$file] = 'status-text'
    }

    # FDEC-318: exact manual SDK transitions published before the repair.
    # Bind both the HEAD blob and the checkout text before adapting either.
    $sdkStatusIdentities = @{
        'FDEC-029-native-rust-sdk/events/20261212T144944214826Z-codex-status-changed.md' = @(
            '2745aa52d87572873d088404127e695ec992a6c9', '186422c7b97b6b790fe8866083b26f9f17730ea75a168f6f56ffb69f80c585fa')
        'FDEC-029-native-rust-sdk/events/20261212T145617822445Z-codex-native-sdk-checkpoint.md' = @(
            'ff5f46fd460e8f4ea0c80dbd4d5edd35e65f18c6', '806c21e9f395e2916ab071c61f32633dbb9795657bed8721514a1f2f745c2b6d')
        'FDEC-030-stable-c-abi/events/20261212T145910307098Z-codex-status-changed.md' = @(
            '61690f2586c9308391f6f4c4caffa1f2950955f8', '7ca4a8230038cb72bacd3739c5650be584a6a371b3cfb0953fe4f85fb3bd813e')
        'FDEC-030-stable-c-abi/events/20261212T151057301570Z-codex-c-abi-checkpoint.md' = @(
            '173b95249ef7650d0440b674732e2568a251f70d', 'c655334813d89d5a5bd43a00a1ac9bb7f5cb816fc628cc6d94afb0e3505e636b')
        'FDEC-031-c-wrapper/events/20261212T151355673540Z-codex-status-changed.md' = @(
            '8cae6c2b855bbff82532ad51dc05b7915c184c38', 'ce1777c241a8f3f352e837c56eb27bc5c917dcc0f9c403b3ae4638e88aa5696f')
    }
    foreach ($name in $sdkStatusIdentities.Keys) {
        $relative = "Tasks/items/foundation/$name"
        $file = Join-Path $Root $relative
        $expectedBlob, $expectedHash = $sdkStatusIdentities[$name]
        if (!(Test-PublishedCompatibilityPath $Root $relative)) {
            throw "Accepted SDK status event not in HEAD: $relative"
        }
        $blob = git -C $Root rev-parse --verify "HEAD:${relative}"
        if ($LASTEXITCODE -ne 0 -or $blob -cne $expectedBlob -or
            !(Test-Path -LiteralPath $file -PathType Leaf) -or (Get-IdentityHash $file) -cne $expectedHash) {
            throw "Accepted SDK status event identity changed: $relative"
        }
        $accepted[$file] = 'status-text'
    }

    # FDEC-320: allow the exact FDEC-319 definition to be projected by 5.6.
    # Older checkouts can lack this record and its publishing commit entirely.
    $definition = 'Tasks/items/governance/FDEC-319-restore-adopted-developer-baseline/TASK.md'
    $definitionPath = Join-Path $Root $definition
    $publication = '11575989f330d3786420d6aaa6e0aa3407777237'
    $previous = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        git -C $Root merge-base --is-ancestor $publication HEAD 2>$null
        $published = $LASTEXITCODE -eq 0
    } finally { $ErrorActionPreference = $previous }
    if ($published -or (Test-Path -LiteralPath $definitionPath)) {
        if (!$published) { throw "Accepted dependency definition lacks published ancestry: $definition" }
        if (!(Test-PublishedCompatibilityPath $Root $definition)) {
            throw "Accepted dependency definition not in HEAD: $definition"
        }
        $blob = git -C $Root rev-parse --verify "HEAD:${definition}"
        if ($LASTEXITCODE -ne 0 -or $blob -cne '206b7f01059c38e6b750a044db0c8a5c3955815d' -or
            !(Test-Path -LiteralPath $definitionPath -PathType Leaf) -or
            (Get-IdentityHash $definitionPath) -cne '95a0bd0f4e993a61dbbfa0f672a80683402b19ad343b0cd3f8a03b757fe975fe') {
            throw "Accepted dependency definition identity changed: $definition"
        }
        $accepted[$definitionPath] = 'initial-dependencies'
    }

    # FDEC-326: the published FDEC-093 event includes an extra word in the
    # relationship. Recover only the exact accepted dependency addition.
    $relationship = 'Tasks/items/quality/FDEC-093-targeted-integration-gate/events/20261214T120753Z-fdec325-dependency-added.md'
    $relationshipPath = Join-Path $Root $relationship
    $publication = '540eecd723eaff1ed4acae9ce86e02834ad70ac7'
    $previous = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        git -C $Root merge-base --is-ancestor $publication HEAD 2>$null
        $published = $LASTEXITCODE -eq 0
    } finally { $ErrorActionPreference = $previous }
    if ($published -or (Test-Path -LiteralPath $relationshipPath)) {
        if (!$published) { throw "Accepted dependency event lacks published ancestry: $relationship" }
        $entry = git -C $Root ls-tree HEAD -- $relationship
        $file = Get-Item -LiteralPath $relationshipPath -Force -ErrorAction SilentlyContinue
        if ($LASTEXITCODE -ne 0 -or $entry -cne "100644 blob 8cfcfb52c580a270dfebce4ec6a8a788e8e6a1c6`t$relationship" -or
            !$file -or $file.PSIsContainer -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            (Get-IdentityHash $relationshipPath) -cne 'b079c424bed66ea754b2fa1e71821d1c7c515d80c32a7fca38b666ee50df158b') {
            throw "Accepted dependency event identity changed or missing: $relationship"
        }
        $accepted[$relationshipPath] = 'fdec-093-dependency-added'
    }
    # FDEC-353: restore only the published S001 membership with its exact bytes.
    $member = 'Tasks/epics/FDEC-EPIC-S001/events/20270101T203052Z-FDEC-352-member-added.md'
    $publication = 'f63f231074ddb0d1bf5369884aedc1167396594d'
    $head = git -C $Root rev-parse HEAD
    if ($LASTEXITCODE -ne 0) { throw 'FDEC-353 missing Git baseline' }
    git -C $Root merge-base --is-ancestor $publication $head
    if ($LASTEXITCODE -eq 0) {
        $identity = @{
            path = $member
            mode = '100644'
            blob = 'c50e8cdb25c64133067f0448f73d64cba2f9407c'
            sha256 = 'ad3ce03e1562512025e68ddb57ce56267497e59d10eb47b29d56e0d9a5bf090d'
        }
        Assert-PublishedRecoveryFile $Root $head $publication $identity -Correction 'FDEC-353'
        $accepted[(Join-Path $Root $member)] = 'membership'
    } elseif ($LASTEXITCODE -ne 1 -or (Test-Path -LiteralPath (Join-Path $Root $member))) {
        throw 'FDEC-353 membership lacks published ancestry'
    }
    return $accepted
}

function Convert-AcceptedDeveloperAdoption([hashtable]$Record, [hashtable]$Adoption) {
    switch ($Adoption[$Record.path]) {
        'atomicity' {
            $inline = '(?m)^atomicity: (\{[^\r\n]+\})\r?$'
            $mapping = [regex]::Match($Record.front, $inline).Groups[1].Value | ConvertFrom-Json
            $outcomes = ConvertTo-Json -InputObject $mapping.outcomes -Compress
            $packets = ConvertTo-Json -InputObject $mapping.packets -Compress
            $independent = ConvertTo-Json -InputObject $mapping.independent_acceptance -Compress
            $definition = @"
atomicity:
  outcomes: $outcomes
  packets: $packets
  independent_acceptance: $independent
  boundary_reason: $($mapping.boundary_reason)
"@
            $Record.front = [regex]::Replace($Record.front, $inline, $definition)
        }
        'status' {
            $from = (Field $Record.front 'status_from').Replace('In Progress', 'InProgress')
            $to = (Field $Record.front 'status_to').Replace('In Progress', 'InProgress')
            $Record.front = $Record.front -replace '(?m)^event_type: "completed"\r?$', 'event_type: status-changed'
            $Record.text += "`n$from -> $to`n"
        }
        'status-text' {
            $Record.text = $Record.text.Replace('In Progress -> ', 'InProgress -> ').Replace(' -> In Progress', ' -> InProgress')
        }
        'initial-dependencies' {
            $Record.front = $Record.front.Replace(
                'initial_dependencies: ["FDEC-317", "FDEC-318"]',
                'initial_dependencies: [FDEC-317, FDEC-318]')
        }
        'fdec-093-dependency-added' {
            if ((Field $Record.front 'event_id') -cne '531f558f-851f-4a31-bde8-9de4e2596b76') {
                throw 'Accepted FDEC-093 dependency event ID changed'
            }
            $Record.text = $Record.text.Replace('Add dependency FDEC-325 for', 'Add FDEC-325 for')
        }
        'membership' {
            $member = Field $Record.front 'work_item_id'
            $Record.text += "`nAdd $member`n"
        }
    }
}

# Project only owner-authorized active sets with exact published identities.
# This is not a general 5.7 scheduling or model-admission implementation.
function Test-AcceptedEpicOverlap([string]$Root, [object[]]$Active) {
    $ids = @($Active | ForEach-Object { $_.id } | Sort-Object)
    $original = 'Tasks/epics/FDEC-EPIC-D004/events/20261202T072929715Z-codex-scope-amended-26e6f997.md'
    $originalHash = 'f30c553bc3207926ca761dea733461a402ddd676c51b2c2c0dea907ceefe1330'
    if (!(Test-PublishedCompatibilityPath $Root $original) -or
        !(Test-IdentityBinding $Root $original $originalHash)) { return $false }
    if (($ids -join ',') -ceq 'FDEC-EPIC-D003,FDEC-EPIC-D004') { return $true }
    if (($ids -join ',') -cnotin @('FDEC-EPIC-D004,FDEC-EPIC-D005',
        'FDEC-EPIC-D003,FDEC-EPIC-D004,FDEC-EPIC-D005')) { return $false }
    $python = 'Tasks/epics/FDEC-EPIC-D005/events/20261203T002500000Z-codex-owner-python-overlap.md'
    $pythonHash = 'f5d82c72d96aefb2027ab24550e34f137019975b9fbe8846bd9c00405892beb3'
    return (Test-PublishedCompatibilityPath $Root $python) -and
        (Test-IdentityBinding $Root $python $pythonHash)
}

# The owner authorized software work on exactly FDEC-032, not its closure,
# any other D005 task, model admission or a general concurrent scheduler.
function Test-ApprovedPythonExecution([string]$Root, [string]$TaskId, [string]$Action, $Parent, [object[]]$Active) {
    if ($TaskId -cne 'FDEC-032' -or $Parent.id -cne 'FDEC-EPIC-D005' -or
        $Action -cnotin @('claim','dispatch','resume','execute')) { return $false }
    $ids = @($Active | ForEach-Object { $_.id } | Sort-Object)
    if (($ids -join ',') -cnotin @('FDEC-EPIC-D004,FDEC-EPIC-D005',
        'FDEC-EPIC-D003,FDEC-EPIC-D004,FDEC-EPIC-D005')) { return $false }
    return (Test-AcceptedEpicOverlap $Root $Active)
}

# The earlier D004 software authorization remains effective alongside the
# subsequent FDEC-032 decision. It does not authorize gates or closure.
function Test-ApprovedRustExecution([string]$Root, [string]$TaskId, [string]$Action, $Parent, [object[]]$Active) {
    if ($TaskId -cnotin @('FDEC-022','FDEC-023','FDEC-024','FDEC-025','FDEC-026','FDEC-253') -or
        $Parent.id -cne 'FDEC-EPIC-D004' -or
        $Action -cnotin @('claim','dispatch','resume','execute')) { return $false }
    $ids = @($Active | ForEach-Object { $_.id } | Sort-Object)
    if (($ids -join ',') -cnotin @('FDEC-EPIC-D003,FDEC-EPIC-D004',
        'FDEC-EPIC-D004,FDEC-EPIC-D005',
        'FDEC-EPIC-D003,FDEC-EPIC-D004,FDEC-EPIC-D005')) { return $false }
    return (Test-AcceptedEpicOverlap $Root $Active)
}

# The original D003 Epic remains active while the owner-authorized software
# work overlaps it. This changes scheduling only: no D003 dependency is
# deferred, and the normal task-level closure proof remains mandatory.
function Test-ApprovedD003Continuation([string]$Root, [string]$TaskId, [string]$Action, $Parent, [object[]]$Active) {
    if ($TaskId -cnotmatch '^FDEC-[0-9]{3}$' -or $Parent.id -cne 'FDEC-EPIC-D003' -or
        $Action -cnotin @('claim','dispatch','resume','execute','close')) { return $false }
    $ids = @($Active | ForEach-Object { $_.id } | Sort-Object)
    if (($ids -join ',') -cnotin @('FDEC-EPIC-D003,FDEC-EPIC-D004',
        'FDEC-EPIC-D003,FDEC-EPIC-D004,FDEC-EPIC-D005')) { return $false }
    return (Test-AcceptedEpicOverlap $Root $Active)
}

# Recognize the historical 5.6 and FDEC-102 rule identities and the exact
# FDEC-317 revisions. This check is shared by the baseline and task reads.
function Test-AdmissionBaselineIdentity([string]$Root, [string]$Path, [string]$Previous) {
    $rules = @{
        'AGENTS.md' = @(
            '43d73ff4c10734dcf7e7710ea7982783d622c29cdf6b2897975a432b5ba8034c',
            '806994a11629e57309deb540f52dc33959d43c5d7ffbe4ce2d5449691f4d84c4',
            'aaa901406e3c6cffba39c1a4fff062372503bdad6b2202e5206d6a360719a46f',
            'e9100dd7b91516bbdbce8e92ccb0aede6cf4708116d4c93d204c3de92d6af2ad',
            '542dbcace9af197d7ecfef35895852a5aed7a292'
        )
        'DEVELOPMENT.md' = @(
            '7de6ccfcacd00f54dbdcd071701ad87ef66c20407d4cb16b73c336526c17e2b8',
            '1305259929eaf37b443706c02376f896fcd0b3edc919272a789867b36453c889',
            '5b9fbf008408938c12bc44c6ebe6ecdb9c4ecb5ca13b5ee9b120796675301813',
            'fd3785b8935b68ca32605ea3500bf58b25ae74fe3e60813f388b56416edd91b0',
            'ad32ceee52920b84b922bb1c0fe9f85dc86710d5'
        )
        'Tasks/AGENTS.md' = @(
            'cf5e70942475a43772dee0472b0ce6d3c3189c71f3981484fa59d8c53d48582d',
            '501c7a96efad4975cef7606cb3147634849f5505bfc00294ec9d4436e6835637',
            '3d6bfd005f51e33cd1defeb809e7fd05ee88f5a309a092478c7ee368eb33c16d',
            '8271be3e5375638b08e36f2ded22be13352e309e3926d37f92157ad0330d7f91',
            'ba57d8cf0b51c3ae9a7a74441ae2e8f1645f556d'
        )
    }
    if (!$rules.ContainsKey($Path)) { return (Test-IdentityBinding $Root $Path $Previous) }
    $originalHash, $originalCanonicalHash, $historicalHash, $adoptedHash, $adoptedBlob = $rules[$Path]
    if ($Previous -cne $originalHash) { return $false }

    $file = Join-Path $Root $Path
    $item = Get-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue
    if (!$item -or $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        return $false
    }
    $directory = Get-Item -LiteralPath $Root -Force
    if ($directory.Attributes -band [IO.FileAttributes]::ReparsePoint) { return $false }
    if ($Path -ceq 'Tasks/AGENTS.md') {
        $directory = Get-Item -LiteralPath (Join-Path $Root 'Tasks') -Force
        if ($directory.Attributes -band [IO.FileAttributes]::ReparsePoint) { return $false }
    }

    $publication = '4afdd2c649a0d28acc567c8756c4a6837f3fb06a'
    $previousPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        git -C $Root merge-base --is-ancestor $publication HEAD 2>$null
        $published = $LASTEXITCODE -eq 0
    } finally { $ErrorActionPreference = $previousPreference }
    $hash = Get-IdentityHash $file
    if (!$published) { return $hash -cin @($originalCanonicalHash, $historicalHash) }

    # Once the adoption is in HEAD's ancestry, a reverted checkout or an
    # exact working copy over a different HEAD entry must fail closed.
    $entry = git -C $Root ls-tree HEAD -- $Path
    return $LASTEXITCODE -eq 0 -and $entry -ceq "100644 blob ${adoptedBlob}`t$Path" -and $hash -ceq $adoptedHash
}
