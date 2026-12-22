# SPDX-License-Identifier: Apache-2.0
$script:releaseInputApi = 'https://api.github.com/repos/fedrnv/FDEmailClassifier'
$script:stageWorkflowPath = '.github/workflows/stage-sdk.yml'

function Assert-GitHubInputId([string]$Id) {
    if ($Id -cnotmatch '\A[1-9][0-9]{0,17}\z') { throw 'Expected a numeric GitHub ID.' }
}

function Get-GitHubInputRecord([string]$Resource) {
    Invoke-RestMethod -Uri "$script:releaseInputApi/$Resource" -MaximumRedirection 0 -TimeoutSec 30 -Headers @{
        Authorization = "Bearer $env:GH_TOKEN"
        Accept = 'application/vnd.github+json'
        'X-GitHub-Api-Version' = '2022-11-28'
    }
}

function Get-StageTitle([string]$Target) {
    switch -CaseSensitive ($Target) {
        'sdk' { 'Stage a signed SDK ZIP' }
        'model' { 'Stage a signed model ZIP' }
        default { throw 'Expected the SDK or model staging target.' }
    }
}

function Assert-GitHubDraftInput([string]$Target, [object]$Approval) {
    $null = Get-StageTitle $Target
    $artifactPattern = if ($Target -ceq 'sdk') {
        '\Afdemailclassifier-sdk-[A-Za-z0-9._-]+\.tar\.gz\z'
    } else {
        '\Afdemailclassifier-model-linux-x86_64\.tar\.xz\z'
    }
    if ($Approval.schema -cne "fdec-$Target-staging-input/v1" -or
        $Approval.asset_name -cnotmatch '\A[A-Za-z0-9][A-Za-z0-9._-]{0,123}\.zip\z' -or
        ($Approval.asset_size -isnot [long] -and $Approval.asset_size -isnot [int]) -or
        $Approval.asset_size -le 0 -or $Approval.asset_size -gt 608174080 -or
        $Approval.zip_sha256 -cnotmatch '\A[0-9a-f]{64}\z' -or
        $Approval.artifact -cnotmatch $artifactPattern) {
        throw "Expected an exact reviewed $Target staging approval."
    }
    Assert-GitHubInputId $Approval.draft_release_id
    Assert-GitHubInputId $Approval.asset_id

    # Draft membership is confirmed by the operator and bound to this asset ID
    # by the reviewed approval. The integration token reads only the asset.
    $asset = Get-GitHubInputRecord "releases/assets/$($Approval.asset_id)"
    if ([string]$asset.id -cne $Approval.asset_id -or $asset.state -cne 'uploaded' -or
        $asset.name -cne $Approval.asset_name -or $asset.digest -cne "sha256:$($Approval.zip_sha256)" -or
        $asset.size -ne $Approval.asset_size) {
        throw 'The draft asset does not match the reviewed ZIP identity.'
    }
}

function Save-GitHubDraftInput([string]$AssetId, [string]$Archive) {
    Assert-GitHubInputId $AssetId
    # curl strips Authorization on cross-origin redirects. GitHub may stream an
    # asset or redirect once to a short-lived HTTPS download URL.
    $status = & curl --disable --silent --fail --location --max-redirs 1 --proto '=https' --proto-redir '=https' `
        --connect-timeout 20 --max-time 600 --max-filesize 608174080 --output $Archive --write-out '%{http_code}' `
        --header "Authorization: Bearer $env:GH_TOKEN" --header 'Accept: application/octet-stream' `
        --header 'X-GitHub-Api-Version: 2022-11-28' -- "$script:releaseInputApi/releases/assets/$AssetId"
    if ($LASTEXITCODE -ne 0 -or $status -cne '200') { throw 'Could not download the exact GitHub draft asset.' }
}

function Get-StageName([string]$Target, [string]$Attempt, [string]$Digest) {
    $null = Get-StageTitle $Target
    Assert-GitHubInputId $Attempt
    if ($Digest -cnotmatch '\A[0-9a-f]{64}\z') { throw 'Expected an exact ZIP SHA-256.' }
    "fdec-$Target-inputs-$Attempt-$Digest.zip"
}

function Get-LatestSdkStageRun {
    $title = Get-StageTitle 'sdk'
    # GitHub caps filtered workflow-run searches at 1,000 records. Select by
    # dispatch order, including failed or in-progress SDK runs.
    for ($page = 1; $page -le 10; $page++) {
        $result = Get-GitHubInputRecord "actions/workflows/stage-sdk.yml/runs?branch=main&event=workflow_dispatch&per_page=100&page=$page"
        $runs = @($result.workflow_runs)
        foreach ($candidate in $runs) {
            if ($candidate.display_title -ceq $title) { return $candidate }
        }
        if ($runs.Count -lt 100) { break }
    }
    throw 'No latest GitHub SDK staging run is available.'
}

function Get-StagedInput([string]$Target, [string]$RunId, [string]$Digest, [string]$ApprovedHead) {
    $title = Get-StageTitle $Target
    if ($Digest -cnotmatch '\A[0-9a-f]{64}\z') { throw 'Expected an exact approved ZIP SHA-256.' }
    if ($Target -ceq 'model' -and (!$RunId -or $ApprovedHead -cnotmatch '\A[0-9a-f]{40}\z')) {
        throw 'Model staging requires an explicit run and the exact approved checkout revision.'
    }
    if ($RunId) {
        Assert-GitHubInputId $RunId
        $run = Get-GitHubInputRecord "actions/runs/$RunId"
    } else {
        $run = Get-LatestSdkStageRun
        $RunId = [string]$run.id
    }
    Assert-GitHubInputId $RunId
    if ([string]$run.id -cne $RunId -or $run.path -cne $script:stageWorkflowPath -or $run.display_title -cne $title -or
        $run.repository.full_name -cne 'fedrnv/FDEmailClassifier' -or
        $run.head_repository.full_name -cne 'fedrnv/FDEmailClassifier' -or
        $run.head_branch -cne 'main' -or $run.event -cne 'workflow_dispatch' -or
        $run.status -cne 'completed' -or $run.conclusion -cne 'success') {
        throw "The selected $Target staging run must be a successful manual main run for that target."
    }
    if ($Target -ceq 'model' -and $run.head_sha -cne $ApprovedHead) {
        throw 'The model staging run must use the exact approved checkout revision.'
    }

    $name = Get-StageName $Target ([string]$run.run_attempt) $Digest
    $result = Get-GitHubInputRecord "actions/runs/$RunId/artifacts?per_page=2&name=$name"
    $matchingAssets = @($result.artifacts)
    if ($result.total_count -ne 1 -or $matchingAssets.Count -ne 1 -or $matchingAssets[0].name -cne $name -or
        $matchingAssets[0].expired -isnot [bool] -or $matchingAssets[0].expired -or
        $matchingAssets[0].digest -cne "sha256:$Digest" -or
        $matchingAssets[0].size_in_bytes -le 0 -or $matchingAssets[0].size_in_bytes -gt 608174080) {
        throw "The current $Target staging attempt has no unique unexpired exact ZIP."
    }
    $artifactId = [string]$matchingAssets[0].id
    Assert-GitHubInputId $artifactId
    [pscustomobject]@{ RunId = $RunId; Attempt = [string]$run.run_attempt; ArtifactId = $artifactId; Name = $name }
}
