$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/acceptance-matrix.ps1"

$root = (Resolve-Path "$PSScriptRoot/../..").Path
$published = @(
    'Tasks/items/ai/FDEC-331-topics-only-local-package',
    'Tasks/items/ai/FDEC-332-topics-only-bound-cpu',
    'Tasks/items/quality/FDEC-333-topics-only-inbox-gate',
    'Tasks/items/quality/FDEC-334-topics-only-independent-review'
)
foreach ($directory in $published) {
    $task = Join-Path $root $directory
    $table = Get-EffectiveCriteria $root $task
    $original = @([regex]::Matches([IO.File]::ReadAllText((Join-Path $task 'TASK.md')),
        '(?m)^\| (AC-[0-9]+) \| (.+?) \|\r?$'))
    if ($table.rows.Count -ne $original.Count -or $original.Count -lt 2) {
        throw "Incomplete compact table: $directory"
    }
    foreach ($row in $table.rows) {
        $expected = @($original | Where-Object { $_.Groups[1].Value -ceq $row.id })
        if ($expected.Count -ne 1 -or $expected[0].Groups[2].Value -cne $row.criterion -or
                (Criterion-Hash $expected[0].Groups[2].Value) -cne $row.criterion_sha256) {
            throw "Changed compact criterion: $directory $($row.id)"
        }
    }
}

$parent = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\','/')
$fixture = Join-Path $parent ('fdec-compact-table-' + [guid]::NewGuid().ToString())
$spec = Join-Path $fixture 'TASK.md'
function Reject-Table($header, $body, $expected) {
    [IO.File]::WriteAllLines($spec, @($header) + @($body))
    try { $null = Get-EffectiveCriteria $fixture $fixture }
    catch {
        if ($_.Exception.Message -ceq $expected) { return }
        throw
    }
    throw "Expected acceptance table rejection: $expected"
}

try {
    $null = [IO.Directory]::CreateDirectory($fixture)
    [IO.File]::WriteAllLines($spec, @('| AC ID | Scenario | Result |', '| AC-01 | Legacy criterion | Pass |'))
    $legacy = Get-EffectiveCriteria $fixture $fixture
    if ($legacy.rows.Count -ne 1 -or $legacy.rows[0].criterion -cne 'Legacy criterion') {
        throw 'Standard heading changed'
    }

    $compact = '| ID | Scenario and expected result |'
    Reject-Table '| ID | General table |' '| AC-01 | Unknown heading |' 'Malformed task acceptance table'
    Reject-Table $compact '| AC-01 | Extra column | Unexpected |' 'Malformed task acceptance table'
    Reject-Table $compact @('| AC-01 | First |', '| AC-01 | Duplicate |') 'Ambiguous task acceptance criteria'

    [IO.File]::WriteAllLines($spec, @($compact, '| AC-01 | Compact criterion |'))
    $rows = (Get-EffectiveCriteria $fixture $fixture).rows
    $matrix = @{ matrix = @(@{
        id = 'AC-01'; criterion_sha256 = $rows[0].criterion_sha256; scenario = 'Read the compact heading'
        level = 'Focused'; command = 'Get-EffectiveCriteria'; environment = 'Local'; expected = 'Criterion matches'
    }) }
    Assert-AcceptanceMatrix $fixture $fixture $matrix
    $matrix.matrix[0].criterion_sha256 = '0' * 64
    try { Assert-AcceptanceMatrix $fixture $fixture $matrix; throw 'Unexpected acceptance' }
    catch { if ($_.Exception.Message -cne 'Stale criterion identity') { throw } }
}
finally {
    if ((Split-Path $fixture -Parent) -cne $parent) { throw 'Fixture escapes the temporary directory' }
    if (Test-Path -LiteralPath $spec) { Remove-Item -LiteralPath $spec }
    if (Test-Path -LiteralPath $fixture) { Remove-Item -LiteralPath $fixture }
}
Write-Output 'PASS: four published compact tables, standard heading, rejection cases and exact matrix digest'
