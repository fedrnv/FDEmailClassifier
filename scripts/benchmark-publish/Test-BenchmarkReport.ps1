# SPDX-License-Identifier: Apache-2.0
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$repo = (Resolve-Path "$PSScriptRoot/../..").Path
$tool = Join-Path $PSScriptRoot 'Review-BenchmarkReport.ps1'
$utf8 = New-Object Text.UTF8Encoding($false)
$files = New-Object 'Collections.Generic.List[string]'

function New-TestFile {
    $path = [IO.Path]::GetTempFileName()
    $files.Add($path)
    $path
}

function Digest([string]$Path) {
    (Get-FileHash -LiteralPath $Path).Hash.ToLowerInvariant()
}

function Set-Json([string]$Path, $Record) {
    [IO.File]::WriteAllText($Path, (($Record | ConvertTo-Json -Compress) + [char]10), $utf8)
}

function Invoke-Review([string[]]$Arguments) {
    $start = New-Object Diagnostics.ProcessStartInfo
    $start.FileName = (Join-Path $PSHOME 'powershell.exe')
    $quoted = @($Arguments | ForEach-Object { '"' + $_ + '"' })
    $start.Arguments = (@('-NoProfile', '-NonInteractive', '-File', ('"' + $tool + '"')) + $quoted) -join ' '
    $start.UseShellExecute = $false
    $start.RedirectStandardOutput = $true
    $start.RedirectStandardError = $true
    $process = [Diagnostics.Process]::Start($start)
    try {
        $stdout = $process.StandardOutput.ReadToEndAsync()
        $stderr = $process.StandardError.ReadToEndAsync()
        $process.WaitForExit()
        @{ code = $process.ExitCode; out = $stdout.Result.Trim(); err = $stderr.Result.Trim() }
    }
    finally { $process.Dispose() }
}

function Assert-Review([string[]]$Arguments, [string]$ExpectedStatus, [string]$ExpectedError) {
    $before = @($files | ForEach-Object { Digest $_ }) -join ','
    $result = Invoke-Review $Arguments
    $after = @($files | ForEach-Object { Digest $_ }) -join ','
    if ($before -cne $after) { throw 'Review changed an input file.' }
    if ($ExpectedError) {
        if ($result.code -ne 2 -or $result.out -or $result.err -cne "benchmark_review: $ExpectedError") {
            throw "Unexpected error boundary for $ExpectedError"
        }
    }
    elseif ($result.code -ne 0 -or $result.err -or $result.out -cne $ExpectedStatus) {
        throw 'Unexpected success status.'
    }
}

try {
    $status = [IO.File]::ReadAllText("$repo/benchmark/reports/availability-v1.json").Trim()
    if ($status -cne '{"schema":"fdec-public-benchmark-report/v1","status":"insufficient_data","reason":"no_approved_public_evaluation"}') {
        throw 'Availability status must contain no claim or identifier.'
    }
    Assert-Review @() $status ''

    $reportPath = New-TestFile
    $approvalPath = New-TestFile
    $packPath = New-TestFile
    # Invented bytes and arithmetic. Never exercise the measured profile using
    # invented cases or approval, and never keep these input records after testing.
    [IO.File]::WriteAllText($packPath, 'invented-software-pack', $utf8)
    $report = [ordered]@{
        schema = 'fdec-public-benchmark-report/v1'; status = 'software_fixture_only'
        purpose = 'software_fixture'; cohort = 'synthetic'
        corpus_sha256 = 'a' * 64; model_sha256 = 'b' * 64; environment_sha256 = 'c' * 64
        case_count = 30; topic_micro_f1_millionths = 800000; limitations = 'synthetic_cohort_only'
    }
    $now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    $approval = [ordered]@{
        schema = 'fdec-public-benchmark-approval/v1'; profile = 'software_fixture'
        decision = 'approved_for_offline_review'
        issued_at_unix_s = $now - 60; expires_at_unix_s = $now + 3600; minimum_case_count = 20
        report_sha256 = ''; fixture_pack_sha256 = (Digest $packPath)
        evaluation_evidence_sha256 = 'd' * 64; source_rights_sha256 = 'e' * 64
        redistribution_review_sha256 = 'f' * 64; disclosure_review_sha256 = '1' * 64
        operator_decision_sha256 = '2' * 64; corpus_sha256 = $report.corpus_sha256
        model_sha256 = $report.model_sha256; environment_sha256 = $report.environment_sha256
    }
    $args = @('-Report', $reportPath, '-FixturePack', $packPath, '-Approval', $approvalPath)
    function Review-Software([string]$ExpectedError) {
        $approval.report_sha256 = Digest $reportPath
        Set-Json $approvalPath $approval
        Assert-Review ($argsForReview + @('-ApprovalSha256', (Digest $approvalPath), '-SoftwareFixture')) $softwareStatus $ExpectedError
    }
    $argsForReview = $args
    $softwareStatus = '{"schema":"fdec-benchmark-review/v1","status":"software_fixture_only"}'

    Set-Json $reportPath $report
    Review-Software ''
    Assert-Review $argsForReview '' 'approval_required'
    Assert-Review ($argsForReview + @('-ApprovalSha256', ('9' * 64), '-SoftwareFixture')) '' 'pin_mismatch'
    Assert-Review ($argsForReview + @('-ApprovalSha256', (Digest $approvalPath))) '' 'invalid_record'
    $unc = @('-Report', $reportPath, '-FixturePack', $packPath, '-Approval', '\\example.invalid\review\approval.json')
    Assert-Review ($unc + @('-ApprovalSha256', (Digest $approvalPath), '-SoftwareFixture')) '' 'invalid_input'
    $duplicate = '{"schema":"invented secret",' + ($approval | ConvertTo-Json -Compress).Substring(1) + [char]10
    [IO.File]::WriteAllText($approvalPath, $duplicate, $utf8)
    Assert-Review ($argsForReview + @('-ApprovalSha256', (Digest $approvalPath), '-SoftwareFixture')) '' 'noncanonical_record'

    $approval.decision = 'denied'
    Review-Software 'approval_denied'
    $approval.decision = 'approved_for_offline_review'
    $approval.expires_at_unix_s = $now - 1
    Review-Software 'approval_not_current'
    $approval.expires_at_unix_s = $now + 3600
    $rights = $approval.source_rights_sha256
    $approval.Remove('source_rights_sha256')
    Review-Software 'invalid_record'
    $approval.Insert(9, 'source_rights_sha256', $rights)
    $approval.model_sha256 = '9' * 64
    Review-Software 'identity_mismatch'
    $approval.model_sha256 = $report.model_sha256
    $packHash = $approval.fixture_pack_sha256
    $approval.fixture_pack_sha256 = '9' * 64
    Review-Software 'pin_mismatch'
    $approval.fixture_pack_sha256 = $packHash

    $report.case_count = 19
    Set-Json $reportPath $report
    Review-Software 'unsupported_cohort'
    $report.case_count = 30
    $report.cohort = 'consented_real'
    Set-Json $reportPath $report
    Review-Software 'invalid_record'
    $report.cohort = 'synthetic'
    $report.status = 'local_only'
    Set-Json $reportPath $report
    Review-Software 'invalid_record'
    $report.status = 'software_fixture_only'
    $report.case_id = 'invented@example.invalid'
    Set-Json $reportPath $report
    Review-Software 'invalid_record'
    $report.Remove('case_id')
    $report.environment_sha256 = 'https://example.invalid/invented'
    Set-Json $reportPath $report
    Review-Software 'identity_mismatch'
    $report.environment_sha256 = $approval.environment_sha256
    $duplicate = '{"schema":"invented secret",' + ($report | ConvertTo-Json -Compress).Substring(1) + [char]10
    [IO.File]::WriteAllText($reportPath, $duplicate, $utf8)
    Review-Software 'noncanonical_record'

    # Pin a malformed record and assert that parser text stays out of output.
    [IO.File]::WriteAllText($reportPath, '{invalid private@example.invalid', $utf8)
    Review-Software 'invalid_input'
    Set-Json $reportPath $report
    Review-Software ''
    $pin = Digest $approvalPath
    [IO.File]::AppendAllText($reportPath, 'changed report bytes', $utf8)
    Assert-Review ($argsForReview + @('-ApprovalSha256', $pin, '-SoftwareFixture')) '' 'pin_mismatch'

    $doc = Join-Path $repo 'docs/benchmark/publication-v1.md'
    $links = [regex]::Matches([IO.File]::ReadAllText($doc), '\]\(([^)]+)\)')
    if ($links.Count -lt 7) { throw 'Missing local methodology and operator links.' }
    foreach ($link in $links) {
        $target = $link.Groups[1].Value
        if ($target -match '[:?#]' -or ![IO.File]::Exists((Join-Path (Split-Path $doc) $target))) {
            throw 'Invalid repository-relative link.'
        }
    }
    Write-Output 'PASS: offline availability, software-only review, fixed rejections, immutable inputs and local links'
}
finally {
    foreach ($file in $files) { [IO.File]::Delete($file) }
}
