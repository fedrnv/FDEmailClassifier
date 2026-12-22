[CmdletBinding()]
param()

. "$PSScriptRoot/VersionLedger.ps1"
. "$PSScriptRoot/../validate_tasks/identity.ps1"
. "$PSScriptRoot/../validate_tasks/request-recovery.ps1"
. "$PSScriptRoot/../validate_tasks/chronology.ps1"
. "$PSScriptRoot/../validate_tasks/github-release-request.ps1"
$versionRoot = (Resolve-Path "$PSScriptRoot/../..").Path

function Get-GitHubVersionJson([string]$Uri) {
    $headers = @('--header', 'Accept: application/vnd.github+json', '--header', 'X-GitHub-Api-Version: 2026-03-10')
    $result = & curl.exe --disable --fail --silent --show-error --proto '=https' --max-time 30 --max-filesize 1048576 @headers -- $Uri
    if ($LASTEXITCODE -ne 0) { throw "GitHub release metadata GET failed: $Uri" }
    ($result -join "`n") | ConvertFrom-Json
}

$head = Invoke-VersionGit rev-parse HEAD
if (Test-Path -LiteralPath (Join-Path $versionRoot $githubVersionRequestPath)) {
    throw 'The authorized GitHub release request already exists'
}
$facts = Get-GitHubVersionFacts $versionRoot $head
$accepted = $facts.receipt
$api = "https://api.github.com/repos/$($accepted.repository)"
$repo = Get-GitHubVersionJson $api
$ref = Get-GitHubVersionJson "$api/git/ref/tags/$($accepted.tag)"
$release = Get-GitHubVersionJson "$api/releases/$($accepted.release_id)"
if ($repo.id -cne $accepted.repository_id -or $repo.full_name -cne $accepted.repository -or
    $repo.private -isnot [bool] -or $repo.private -or
    $ref.ref -cne "refs/tags/$($accepted.tag)" -or $ref.object.type -cne 'commit' -or
    $ref.object.sha -cne $accepted.producer -or
    $release.id -cne $accepted.release_id -or $release.tag_name -cne $accepted.tag -or
    $release.draft -isnot [bool] -or $release.draft -or $release.prerelease -isnot [bool] -or $release.prerelease -or
    $release.published_at -cne $accepted.published_at -or $release.html_url -cne $accepted.url -or
    $release.assets -isnot [array] -or $release.assets.Count -ne $accepted.assets.Count) {
    throw 'Live GitHub release or tag does not match the authorized public release'
}

$receipt = [ordered]@{
    schema = $accepted.schema
    repository = $repo.full_name
    repository_id = $repo.id
    release_id = $release.id
    tag = $release.tag_name
    producer = $ref.object.sha
    published_at = $release.published_at
    url = $release.html_url
    assets = @()
}
$local = Join-Path $versionRoot 'local'
$null = [IO.Directory]::CreateDirectory($local)
if ((Get-Item -LiteralPath $local -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
    throw 'The GitHub release readback requires an unredirected local scratch directory'
}
$temporaryAsset = Join-Path $local ('fdec351-release-' + [guid]::NewGuid().ToString('N') + '.download')
try {
    foreach ($asset in $accepted.assets) {
        $matches = @($release.assets | Where-Object name -CEQ $asset.name)
        $url = "https://github.com/$($accepted.repository)/releases/download/$($accepted.tag)/$($asset.name)"
        if ($matches.Count -ne 1 -or $matches[0].id -cne $asset.id -or $matches[0].size -cne $asset.bytes -or
            $matches[0].digest -cne "sha256:$($asset.sha256)" -or $matches[0].browser_download_url -cne $url) {
            throw "Live GitHub asset metadata differs from approved inventory: $($asset.name)"
        }
        $limits = @('--max-time', '120', '--max-filesize', [string]$asset.bytes, '--output', $temporaryAsset)
        & curl.exe --disable --fail --silent --show-error --location --proto '=https' --proto-redir '=https' @limits -- $url
        if ($LASTEXITCODE -ne 0) { throw "Public GitHub asset GET failed: $($asset.name)" }
        $bytes = (Get-Item -LiteralPath $temporaryAsset).Length
        $digest = (Get-FileHash -LiteralPath $temporaryAsset -Algorithm SHA256).Hash.ToLowerInvariant()
        if ($bytes -ne $asset.bytes -or $digest -cne $asset.sha256) {
            throw "Public GitHub asset bytes differ from approved inventory: $($asset.name)"
        }
        # The receipt retains API integer widths after the file size check.
        $receipt.assets += [ordered]@{ id = $matches[0].id; name = $matches[0].name; bytes = $matches[0].size; sha256 = $digest }
    }
} finally {
    [IO.File]::Delete($temporaryAsset)
}

$receiptText = ConvertTo-VersionJson $receipt
Assert-GitHubVersionReceipt ($receiptText | ConvertFrom-Json) $accepted
$request = [ordered]@{
    schema = 'fdtasks-version-request/v1'
    request_id = 'github-release-493009367'
    type = 'release_published'
    epic_id = 'FDEC-EPIC-D016'
    work_item_id = 'FDEC-347'
    summary = 'Record verified GitHub SDK release v0.1.0.0 (release 493009367).'
    verification = $facts.verification
}

[pscustomobject]@{
    request_path = $githubVersionRequestPath
    request = ConvertTo-VersionJson $request
    receipt_path = $githubVersionReceiptPath
    receipt = $receiptText
}
