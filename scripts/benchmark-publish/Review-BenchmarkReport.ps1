# SPDX-License-Identifier: Apache-2.0
param(
    [string]$Report,
    [string]$FixturePack,
    [string]$Approval,
    [string]$ApprovalSha256,
    [switch]$SoftwareFixture
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$utf8 = New-Object Text.UTF8Encoding($false, $true)

function Get-Sha256([IO.Stream]$Stream) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { [BitConverter]::ToString($sha.ComputeHash($Stream)).Replace('-', '').ToLowerInvariant() }
    finally { $sha.Dispose() }
}

function Open-Input([string]$Path, [long]$Limit) {
    if ($Path -notmatch '\A[a-zA-Z]:[\\/][^:]+\z') { throw 'invalid_input' }
    $fullPath = [IO.Path]::GetFullPath($Path)
    $driveRoot = [IO.Path]::GetPathRoot($fullPath)
    $drive = New-Object IO.DriveInfo($driveRoot)
    if ($drive.DriveType -ne [IO.DriveType]::Fixed) { throw 'invalid_input' }
    $pathEntry = $driveRoot
    foreach ($segment in $fullPath.Substring($driveRoot.Length).Split([IO.Path]::DirectorySeparatorChar)) {
        $pathEntry = Join-Path $pathEntry $segment
        $item = Get-Item -LiteralPath $pathEntry -Force
        if ($item.Attributes.HasFlag([IO.FileAttributes]::ReparsePoint)) { throw 'invalid_input' }
    }
    if ($item -isnot [IO.FileInfo]) {
        throw 'invalid_input'
    }
    $stream = [IO.File]::Open($item.FullName, 'Open', 'Read', 'Read')
    if ($stream.Length -lt 1 -or $stream.Length -gt $Limit) {
        $stream.Dispose()
        throw 'invalid_input'
    }
    $stream
}

function Read-Record([string]$Path, [string]$Expected) {
    $stream = Open-Input $Path 16384
    $buffer = New-Object IO.MemoryStream
    try {
        $stream.CopyTo($buffer)
        $buffer.Position = 0
        if ((Get-Sha256 $buffer) -cne $Expected) { throw 'pin_mismatch' }
        $json = $utf8.GetString($buffer.ToArray())
        @{ json = $json; value = (ConvertFrom-Json -InputObject $json) }
    }
    finally { $buffer.Dispose(); $stream.Dispose() }
}

function Assert-Keys($Value, [string[]]$Keys) {
    if ($Value -isnot [pscustomobject] -or
        @(Compare-Object @($Value.PSObject.Properties.Name) $Keys -CaseSensitive).Count -ne 0) {
        throw 'invalid_record'
    }
}

function Test-Digest($Value) {
    $Value -is [string] -and $Value -cmatch '\A[0-9a-f]{64}\z'
}

function Test-Number($Value, [long]$Minimum, [long]$Maximum) {
    ($Value -is [int] -or $Value -is [long]) -and $Value -ge $Minimum -and $Value -le $Maximum
}

function Assert-Literal($Value, [string]$Expected) {
    if ($Value -isnot [string] -or $Value -cne $Expected) { throw 'invalid_record' }
}

function Assert-Canonical($Record, [string[]]$Keys) {
    # Reject duplicate names, comments and hidden bytes even when accepted by
    # the PowerShell JSON parser.
    $canonical = [ordered]@{}
    foreach ($key in $Keys) { $canonical[$key] = $Record.value.$key }
    if ($Record.json -cne (($canonical | ConvertTo-Json -Compress) + [char]10)) {
        throw 'noncanonical_record'
    }
}

if (!$Report -and !$FixturePack -and !$Approval -and !$ApprovalSha256 -and !$SoftwareFixture) {
    Write-Output '{"schema":"fdec-public-benchmark-report/v1","status":"insufficient_data","reason":"no_approved_public_evaluation"}'
    return
}

try {
    if (!$Report -or !$FixturePack -or !$Approval -or !(Test-Digest $ApprovalSha256)) {
        throw 'approval_required'
    }
    $approvalRecord = Read-Record $Approval $ApprovalSha256
    $approved = $approvalRecord.value
    $identifiers = @('corpus_sha256', 'model_sha256', 'environment_sha256')
    $pins = @('report_sha256', 'fixture_pack_sha256', 'evaluation_evidence_sha256',
        'source_rights_sha256', 'redistribution_review_sha256', 'disclosure_review_sha256',
        'operator_decision_sha256') + $identifiers
    $approvalKeys = @('schema', 'profile', 'decision', 'issued_at_unix_s', 'expires_at_unix_s',
        'minimum_case_count') + $pins
    Assert-Keys $approved $approvalKeys
    Assert-Literal $approved.schema 'fdec-public-benchmark-approval/v1'
    $profile = if ($SoftwareFixture) { 'software_fixture' } else { 'public_evaluation' }
    Assert-Literal $approved.profile $profile
    if ($approved.decision -isnot [string] -or $approved.decision -cne 'approved_for_offline_review') {
        throw 'approval_denied'
    }
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    if (!(Test-Number $approved.issued_at_unix_s 0 $now) -or
        !(Test-Number $approved.expires_at_unix_s ($now + 1) 253402300799)) {
        throw 'approval_not_current'
    }
    foreach ($key in $pins) {
        if (!(Test-Digest $approved.$key)) { throw 'invalid_record' }
    }
    if (!(Test-Number $approved.minimum_case_count 1 10000)) { throw 'invalid_record' }
    Assert-Canonical $approvalRecord $approvalKeys

    $reportRecord = Read-Record $Report $approved.report_sha256
    $candidate = $reportRecord.value
    $reportKeys = @('schema', 'status', 'purpose', 'cohort') + $identifiers +
        @('case_count', 'topic_micro_f1_millionths', 'limitations')
    Assert-Keys $candidate $reportKeys
    Assert-Literal $candidate.schema 'fdec-public-benchmark-report/v1'
    $expectedStatus = if ($SoftwareFixture) { 'software_fixture_only' } else { 'measured' }
    Assert-Literal $candidate.status $expectedStatus
    Assert-Literal $candidate.purpose $profile
    Assert-Literal $candidate.cohort 'synthetic'
    Assert-Literal $candidate.limitations 'synthetic_cohort_only'
    foreach ($key in $identifiers) {
        if (!(Test-Digest $candidate.$key) -or $candidate.$key -cne $approved.$key) {
            throw 'identity_mismatch'
        }
    }
    if (!(Test-Number $candidate.case_count $approved.minimum_case_count 10000)) {
        throw 'unsupported_cohort'
    }
    if (!(Test-Number $candidate.topic_micro_f1_millionths 0 1000000)) { throw 'invalid_record' }
    Assert-Canonical $reportRecord $reportKeys

    # Validate the pack identity without listing or extracting its contents.
    $pack = Open-Input $FixturePack 67108864
    try {
        if ((Get-Sha256 $pack) -cne $approved.fixture_pack_sha256) { throw 'pin_mismatch' }
    }
    finally { $pack.Dispose() }
    if ([DateTimeOffset]::UtcNow.ToUnixTimeSeconds() -ge $approved.expires_at_unix_s) {
        throw 'approval_not_current'
    }

    if ($SoftwareFixture) {
        Write-Output '{"schema":"fdec-benchmark-review/v1","status":"software_fixture_only"}'
    }
    else {
        Write-Output '{"schema":"fdec-benchmark-review/v1","status":"offline_review_passed"}'
    }
}
catch {
    $code = $_.Exception.Message
    if ($code -cnotin @('approval_required','approval_denied','approval_not_current',
        'pin_mismatch','identity_mismatch','unsupported_cohort','invalid_input',
        'invalid_record','noncanonical_record')) { $code = 'invalid_input' }
    [Console]::Error.WriteLine("benchmark_review: $code")
    exit 2
}
