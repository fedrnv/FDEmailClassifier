$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../..").Path
. "$PSScriptRoot/identity.ps1"
. "$PSScriptRoot/developer-adoption.ps1"
$admission = Join-Path $PSScriptRoot 'admission.ps1'

function Assert-Rejected([scriptblock]$Run, [string]$Expected) {
    try { $null = & $Run }
    catch {
        if ($_.Exception.Message -ceq $Expected) { return }
        throw
    }
    throw "Expected rejection: $Expected"
}

$rules = @('AGENTS.md', 'DEVELOPMENT.md', 'Tasks/AGENTS.md')
$inventory = (Get-Content "$root/Tasks/policy/adoption-5.6.json" -Raw | ConvertFrom-Json).inventory
$expected = @{}
$adopted = @{}
foreach ($rule in $rules) {
    $expected[$rule] = ($inventory | Where-Object path -CEQ $rule).sha256
    $adopted[$rule] = [IO.File]::ReadAllBytes((Join-Path $root $rule))
}

& $admission -Root $root
$parent = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\', '/')
$fixture = Join-Path $parent ('fdec-adoption-' + [guid]::NewGuid().ToString('N'))
if ([IO.Path]::GetDirectoryName($fixture) -cne $parent -or (Test-Path -LiteralPath $fixture)) {
    throw 'Unsafe fixture path'
}
git -C $root worktree add --quiet --detach $fixture HEAD
if ($LASTEXITCODE -ne 0) { throw 'Cannot create disposable adoption fixture' }
try {
    foreach ($action in 'claim','dispatch','resume','execute','close') {
        Assert-Rejected {
            & $admission -Root $fixture -TaskId FDEC-001 -ReadinessFile 'evidence/fdec319-absent.json' -Action $action
        } 'Missing accepted readiness'
    }
    Assert-Rejected { & $admission -Root $fixture -TaskId FDEC-319 -Action close } 'Stale task or policy readiness'

    $target = Join-Path $fixture 'redirected-rule.md'
    foreach ($rule in $rules) {
        $file = Join-Path $fixture $rule
        $message = "Accepted baseline changed or missing: $rule"
        [IO.File]::AppendAllText($file, "`nChanged fixture content.`n")
        Assert-Rejected { & $admission -Root $fixture } $message
        [IO.File]::Delete($file)
        Assert-Rejected { & $admission -Root $fixture } $message
        [IO.File]::WriteAllBytes($target, $adopted[$rule])
        New-Item -ItemType SymbolicLink -Path $file -Target $target | Out-Null
        Assert-Rejected { & $admission -Root $fixture } $message
        [IO.File]::Delete($file)
        [IO.File]::WriteAllBytes($file, $adopted[$rule])
    }
    [IO.File]::Delete($target)

    $tasks = Join-Path $fixture 'Tasks'
    $relocatedTasks = Join-Path $fixture 'redirected-Tasks'
    [IO.Directory]::Move($tasks, $relocatedTasks)
    try {
        New-Item -ItemType Junction -Path $tasks -Target $relocatedTasks | Out-Null
        Assert-Rejected { & $admission -Root $fixture } 'Accepted baseline changed or missing: Tasks/AGENTS.md'
    } finally {
        if (Test-Path -LiteralPath $tasks) { [IO.Directory]::Delete($tasks) }
        [IO.Directory]::Move($relocatedTasks, $tasks)
    }

    $rule = 'AGENTS.md'
    $file = Join-Path $fixture $rule
    $message = "Accepted baseline changed or missing: $rule"
    $predecessor = '4afdd2c649a0d28acc567c8756c4a6837f3fb06a^'
    git -C $fixture restore --source $predecessor -- $rule
    if ($LASTEXITCODE -ne 0) { throw 'Cannot restore historical fixture rule' }
    Assert-Rejected { & $admission -Root $fixture } $message
    [IO.File]::WriteAllBytes($file, $adopted[$rule])

    [IO.File]::AppendAllText($file, "`nChanged fixture HEAD.`n")
    git -C $fixture -c user.name=Fixture -c user.email=fixture@example.invalid commit --quiet -m 'Change fixture HEAD rule' -- $rule
    if ($LASTEXITCODE -ne 0) { throw 'Cannot commit changed fixture rule' }
    [IO.File]::WriteAllBytes($file, $adopted[$rule])
    Assert-Rejected { & $admission -Root $fixture } $message
    git -C $fixture restore -- $rule
    if ($LASTEXITCODE -ne 0) { throw 'Cannot restore fixture rule' }

    $original = '6a74cdf773f6bcca500c1f9af70c199c3ad894e7'
    foreach ($revision in $original, $predecessor) {
        git -C $fixture checkout --quiet --detach $revision
        if ($LASTEXITCODE -ne 0) { throw "Cannot check out historical fixture: $revision" }
        foreach ($rule in $rules) {
            if (!(Test-AdmissionBaselineIdentity $fixture $rule $expected[$rule])) {
                throw "Historical baseline identity rejected: $revision $rule"
            }
        }
    }
    foreach ($rule in $rules) {
        [IO.File]::WriteAllBytes((Join-Path $fixture $rule), $adopted[$rule])
        if (Test-AdmissionBaselineIdentity $fixture $rule $expected[$rule]) {
            throw "Adopted rule outside publishing ancestry accepted: $rule"
        }
    }
    Assert-Rejected { & $admission -Root $fixture } $message
    git -C $fixture -c user.name=Fixture -c user.email=fixture@example.invalid commit --quiet -m 'Copy exact rules into unpublished history' -- $rules
    if ($LASTEXITCODE -ne 0) { throw 'Cannot commit unpublished fixture rules' }
    foreach ($rule in $rules) {
        if (Test-AdmissionBaselineIdentity $fixture $rule $expected[$rule]) {
            throw "Exact copied rule in unpublished history accepted: $rule"
        }
    }
    Assert-Rejected { & $admission -Root $fixture } $message
    Write-Output 'PASS: historical rules read, changed, missing, redirected and unpublished rules reject, and all actions require task readiness'
} finally {
    git -C $root worktree remove --force $fixture
    if ($LASTEXITCODE -ne 0) { throw "Cannot remove disposable adoption fixture: $fixture" }
}
