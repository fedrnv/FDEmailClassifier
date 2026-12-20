[CmdletBinding()]
param(
    [Parameter(Mandatory)][switch]$DisposableCheckout,
    [Parameter(Mandatory)][string]$ExpectedOrigin,
    [Parameter(Mandatory)][ValidatePattern('\A[a-f0-9]{40}\z')][string]$AuthorizedGenesis
)

. "$PSScriptRoot/VersionLedger.ps1"
$versionRoot = (Resolve-Path "$PSScriptRoot/../..").Path

function Get-RemoteVersionMain {
    $refs = @(Invoke-VersionGit ls-remote --exit-code origin refs/heads/main)
    if ($refs.Count -ne 1 -or $refs[0] -cnotmatch '^([a-f0-9]{40})\trefs/heads/main$') {
        throw 'Cannot identify authoritative origin/main'
    }
    $Matches[1]
}

function Assert-VersionAncestor([string]$Ancestor, [string]$Descendant) {
    $null = Invoke-VersionGit merge-base --is-ancestor $Ancestor $Descendant
}

function New-VersionCommit([string]$Head, $Files) {
    # Use a private index and write Git objects directly. The checkout and its
    # index never contain a partially allocated ledger, even if Git fails.
    $gitDir = Invoke-VersionGit rev-parse --absolute-git-dir
    $stem = Join-Path $gitDir ('version-' + [guid]::NewGuid().ToString('N'))
    $privateIndex = "$stem.index"
    $payload = "$stem.data"
    $oldIndex = $env:GIT_INDEX_FILE
    try {
        $env:GIT_INDEX_FILE = $privateIndex
        $null = Invoke-VersionGit read-tree $Head
        foreach ($path in $Files.Keys) {
            [IO.File]::WriteAllText($payload, $Files[$path], $versionUtf8)
            $blob = Invoke-VersionGit hash-object -w --no-filters '--' $payload
            $null = Invoke-VersionGit update-index --add --cacheinfo "100644,$blob,$path"
        }
        $tree = Invoke-VersionGit write-tree
        Invoke-VersionGit commit-tree $tree -p $Head -m 'chore(version): allocate verified FDTasks closures'
    } finally {
        $env:GIT_INDEX_FILE = $oldIndex
        foreach ($path in $privateIndex, $payload) { [IO.File]::Delete($path) }
    }
}

if (!$DisposableCheckout -or $env:GITHUB_ACTIONS -or $env:CI -or $env:TF_BUILD -or $env:BUILD_BUILDID) {
    throw 'Version publication requires a local disposable checkout'
}
foreach ($option in 'GIT_DIR','GIT_COMMON_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_OBJECT_DIRECTORY',
    'GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_NAMESPACE','GIT_REPLACE_REF_BASE','GIT_CONFIG_COUNT','GIT_CONFIG_PARAMETERS') {
    if ([Environment]::GetEnvironmentVariable($option)) { throw "Git environment override is unsupported: $option" }
}
$env:GIT_NO_REPLACE_OBJECTS = '1'
$env:GIT_TERMINAL_PROMPT = '0'
$env:GCM_INTERACTIVE = 'never'
$clock = [DateTimeOffset]::UtcNow
if (!(Test-Path -LiteralPath (Join-Path $versionRoot '.git') -PathType Leaf) -or
    (Invoke-VersionGit rev-parse --abbrev-ref HEAD) -cne 'HEAD' -or
    (Invoke-VersionGit rev-parse --is-shallow-repository) -ne 'false' -or
    @(Invoke-VersionGit status --porcelain=v1 --untracked-files=all --ignored=matching).Count) {
    throw 'Version publication requires a clean, full-history detached Git worktree'
}
if ($ExpectedOrigin -cnotmatch '\Ahttps://[A-Za-z0-9.-]+(?::[0-9]+)?/[A-Za-z0-9._/-]+\z' -and
    !([IO.Path]::IsPathRooted($ExpectedOrigin) -and (Test-Path -LiteralPath $ExpectedOrigin -PathType Container))) {
    throw 'Expected origin must be an HTTPS repository or an absolute local Git fixture'
}
foreach ($remoteRole in @(@('--all'), @('--push', '--all'))) {
    $urls = @(Invoke-VersionGit remote get-url @remoteRole origin)
    if ($urls.Count -ne 1 -or $urls[0] -cne $ExpectedOrigin) {
        throw 'Git fetch and push origin must both match the authorized endpoint'
    }
}
$start = Invoke-VersionGit rev-parse HEAD
$checkedOut = $start
try {
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        $base = Get-RemoteVersionMain
        $null = Invoke-VersionGit fetch --no-tags --no-write-fetch-head origin $base
        Assert-VersionAncestor $checkedOut $base
        if ($checkedOut -cne $base) {
            $changed = @(Invoke-VersionGit diff --name-only $start $base '--' scripts/version scripts/validate_tasks                 AGENTS.md DEVELOPMENT.md REPOSITORY_RULES.md Tasks/AGENTS.md Tasks/policy                 Tasks/developer-policy.json Tasks/FDTasks_5_13_ADOPTION.md Tasks/tasks_file_structure_v5_13.md)
            if ($changed.Count) { throw 'Allocator or governing sources changed. Restart from the current published checkout.' }
            $null = Invoke-VersionGit switch --detach $base
            $checkedOut = $base
        }
        $allocation = Get-VersionAllocation $base $AuthorizedGenesis $clock
        if (!$allocation.allocated) {
            if ((Get-RemoteVersionMain) -ceq $base) {
                [pscustomobject]@{ revision = $base; version = $allocation.version; allocated = 0 }
                return
            }
            continue
        }
        $candidate = New-VersionCommit $base $allocation.files
        if ((Get-RemoteVersionMain) -cne $base) { continue }

        $pushFailure = $null
        try { $null = Invoke-VersionGit push origin "$($candidate):refs/heads/main" }
        catch { $pushFailure = $_ }
        # Reconcile a rejected or uncertain push before considering another commit.
        $published = Get-RemoteVersionMain
        $null = Invoke-VersionGit fetch --no-tags --no-write-fetch-head origin $published
        Assert-VersionAncestor $base $published
        if ($published -ceq $candidate -or @(Invoke-VersionGit rev-list --first-parent "$($base)..$published") -ccontains $candidate) {
            [pscustomobject]@{ revision = $candidate; version = $allocation.version; allocated = $allocation.allocated }
            return
        }
        if ($published -ceq $base -and $pushFailure) { throw $pushFailure }
    }
    throw 'Version publication could not reconcile origin/main within three attempts'
} finally {
    if ($checkedOut -cne $start) { $null = Invoke-VersionGit switch --detach $start }
}
