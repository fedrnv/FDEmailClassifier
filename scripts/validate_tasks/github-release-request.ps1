# FDEC-351 admits exactly one independently accepted GitHub SDK release.
$githubVersionRequestPath = 'Tasks/version-requests/github-release-493009367.json'
$githubVersionReceiptPath = 'Tasks/items/governance/FDEC-351-record-verified-github-release-version/evidence/github-public-readback-v1.json'
$githubVersionAuthorityPath = 'Tasks/items/governance/FDEC-351-record-verified-github-release-version/evidence/ledger-authority-v1.json'
$githubVersionIssuanceTask = 'Tasks/items/operations/FDEC-347-issue-approved-github-release'
$githubVersionIssuanceCommit = 'ffc1873bf0532efe17f6916c0c1a7d17de1a894d'
$githubVersionAuthorityCommit = '69385918eccfb79edf189a40d0ec8552ba23cb4e'

function Get-GitHubVersionFirstPublication([string]$Root, [string]$Head, [string]$Path) {
    @(Get-ChronologyGitOutput $Root @('log', '--first-parent', '--reverse', '--format=%H', '--diff-filter=A',
        '--no-renames', $Head, '--', ":(literal)$Path"))
}

function Assert-GitHubVersionFile([string]$Root, [string]$Revision, [string]$Path) {
    $file = Get-Item -LiteralPath (Join-Path $Root $Path) -Force
    if ($file.PSIsContainer) { throw "GitHub release evidence is not a regular file: $Path" }
    for ($entry = $file; $entry.FullName -ne $Root; $entry = Get-Item -LiteralPath (Split-Path $entry.FullName) -Force) {
        if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Redirected GitHub release evidence: $Path" }
    }
    $blob = Get-ChronologyGitOutput $Root @('hash-object', '--no-filters', '--', $Path)
    if ($Revision) {
        $tree = Get-ChronologyGitOutput $Root @('ls-tree', $Revision, '--', ":(literal)$Path")
        if ($tree -cne "100644 blob $blob`t$Path") { throw "GitHub release evidence differs from its published bytes: $Path" }
    } else {
        $index = Get-ChronologyGitOutput $Root @('ls-files', '--stage', '--', ":(literal)$Path")
        if ($index -cne "100644 $blob 0`t$Path") { throw "GitHub release evidence differs from its staged bytes: $Path" }
    }
}

function Get-GitHubVersionFacts([string]$Root, [string]$Head) {
    $issuanceReadiness = "$githubVersionIssuanceTask/evidence/github-issuance-closure-readiness-v1.json"
    $issuanceReceipt = "$githubVersionIssuanceTask/evidence/github-issuance-verification-v1.md"
    $issuanceReview = "$githubVersionIssuanceTask/evidence/github-issuance-independent-review-v1.md"
    if ((Get-GitHubVersionFirstPublication $Root $Head 'Tasks/version-requests/FDEC-347.json') -cne $githubVersionIssuanceCommit -or
        (Get-GitHubVersionFirstPublication $Root $Head $githubVersionAuthorityPath) -cne $githubVersionAuthorityCommit) {
        throw 'Missing first-parent GitHub issuance or ledger authority'
    }
    foreach ($path in @('Tasks/version-requests/FDEC-347.json', $issuanceReadiness, $issuanceReceipt, $issuanceReview)) {
        Assert-GitHubVersionFile $Root $githubVersionIssuanceCommit $path
        Assert-GitHubVersionFile $Root $Head $path
    }
    Assert-GitHubVersionFile $Root $githubVersionAuthorityCommit $githubVersionAuthorityPath
    Assert-GitHubVersionFile $Root $Head $githubVersionAuthorityPath
    $authority = Read-RequestJson (Join-Path $Root $githubVersionAuthorityPath)
    $accepted = Read-RequestJson (Join-Path $Root $issuanceReadiness)
    $destination = $accepted.production_destination
    $release = $accepted.published_release
    if ($authority.schema -cne 'fdec-github-release-ledger-authority/v1' -or $authority.task_id -cne 'FDEC-351' -or
        $authority.issuance_closure -cne $githubVersionIssuanceCommit -or $authority.issuance_readiness.path -cne $issuanceReadiness -or
        $authority.issuance_readiness.sha256 -cne (Get-IdentityHash (Join-Path $Root $issuanceReadiness)) -or
        $authority.repository -cne $destination.repository -or $authority.release_id -cne $release.id -or
        $authority.tag -cne $destination.tag -or $authority.producer -cne $destination.producer) {
        throw 'GitHub release evidence does not match ledger authority'
    }

    [pscustomobject]@{
        receipt = [ordered]@{
            schema = 'fdec-github-release-public-readback/v1'
            repository = $destination.repository
            repository_id = $destination.repository_id
            release_id = $release.id
            tag = $destination.tag
            producer = $destination.producer
            published_at = $release.published_at
            url = $release.url
            assets = @(foreach ($asset in $accepted.approved_upload_inventory) {
                [ordered]@{ id = $release.asset_ids.($asset.name); name = $asset.name; bytes = $asset.bytes; sha256 = $asset.sha256 }
            })
        }
        version = $destination.release_version
        verification = @($githubVersionReceiptPath, $githubVersionAuthorityPath, $issuanceReceipt, $issuanceReview)
    }
}

function Assert-GitHubVersionReceipt($Actual, $Expected) {
    Request-ExactKeys $Actual @($Expected.Keys)
    foreach ($key in $Expected.Keys | Where-Object { $_ -cne 'assets' }) {
        if ($Actual.$key -cne $Expected[$key] -or $Actual.$key.GetType() -ne $Expected[$key].GetType()) {
            throw "GitHub release readback does not match accepted $key"
        }
    }
    if ($Actual.assets -isnot [array] -or $Actual.assets.Count -ne $Expected.assets.Count) {
        throw 'GitHub release readback does not match accepted inventory'
    }
    for ($i = 0; $i -lt $Expected.assets.Count; $i++) {
        $asset = $Actual.assets[$i]
        $approved = $Expected.assets[$i]
        Request-ExactKeys $asset @($approved.Keys)
        foreach ($key in $approved.Keys) {
            if ($asset.$key -cne $approved[$key] -or $asset.$key.GetType() -ne $approved[$key].GetType()) {
                throw "GitHub release readback asset differs from the accepted inventory: $($approved.name) $key"
            }
        }
    }
}

function Assert-GitHubVersionRequest([string]$Root, [string]$Head, $Entry) {
    $request = $Entry.request
    if ($Entry.path -cne $githubVersionRequestPath) {
        throw 'Release/major requests require the dedicated verified GitHub release publisher'
    }
    Request-ExactKeys $request @('schema','request_id','type','epic_id','work_item_id','summary','verification')
    foreach ($key in 'schema','request_id','type','epic_id','work_item_id','summary') {
        if ($request.$key -isnot [string]) { throw "GitHub release request $key must be a string" }
    }
    if ($request.schema -cne 'fdtasks-version-request/v1' -or $request.request_id -cne 'github-release-493009367' -or
        $request.epic_id -cne 'FDEC-EPIC-D016' -or $request.work_item_id -cne 'FDEC-347' -or
        [string]::IsNullOrWhiteSpace($request.summary)) {
        throw 'GitHub release request does not match the authorized identity'
    }
    $first = @(Get-GitHubVersionFirstPublication $Root $Head $Entry.path)
    if ($first.Count -gt 1) { throw 'Duplicate first-parent GitHub release request publication' }
    # Historic replay requires the exact receipt at the request's first publication.
    # A prospective publication must bind its staged receipt and request bytes.
    $facts = Get-GitHubVersionFacts $Root $(if ($first.Count) { $first[0] } else { $Head })
    if ($first.Count) {
        Assert-GitHubVersionFile $Root $first[0] $Entry.path
        Assert-GitHubVersionFile $Root $first[0] $githubVersionReceiptPath
        Assert-GitHubVersionFile $Root $Head $Entry.path
        Assert-GitHubVersionFile $Root $Head $githubVersionReceiptPath
        # A later commit cannot replace the accepted owner or issuance evidence.
        if ($first[0] -cne $Head) { $null = Get-GitHubVersionFacts $Root $Head }
    } else {
        Assert-GitHubVersionFile $Root '' $Entry.path
        Assert-GitHubVersionFile $Root '' $githubVersionReceiptPath
    }
    if ($request.verification -isnot [array] -or
        $request.verification.Count -ne $facts.verification.Count -or
        @($request.verification | Where-Object { $_ -isnot [string] }).Count -or
        @(Compare-Object $request.verification $facts.verification -CaseSensitive -SyncWindow 0).Count) {
        throw 'GitHub release request does not match the authorized verification references'
    }
    $receiptPath = Join-Path $Root $githubVersionReceiptPath
    Assert-GitHubVersionReceipt (Read-RequestJson $receiptPath) $facts.receipt
    return $facts.version
}
