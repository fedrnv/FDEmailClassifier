param([string]$Root = (Resolve-Path "$PSScriptRoot/../..").Path)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/identity.ps1"
. "$PSScriptRoot/request-recovery.ps1"

function Assert-Rejected([scriptblock]$Run, [string]$Expected) {
    try { $null = & $Run }
    catch {
        if ($_.Exception.Message -ceq $Expected) { return }
        throw
    }
    throw "Expected rejection: $Expected"
}

$validator = Join-Path $PSScriptRoot 'repository.ps1'
$publication = 'd6ca75274bb232cffe4938e6fec03f48ff3f88e5'
$request = 'Tasks/version-requests/FDEC-021.json'
$result = 'Tasks/epics/FDEC-EPIC-D003/reviews/R001/RESULT.md'
$item = 'Tasks/items/quality/FDEC-021-independent-acceptance-review'
$first = "$item/events/20261213T220358Z-codex-status-changed-review-done.md"
$proof = "$item/evidence/independent-review-closure-proof-v1.json"
$otherItem = 'Tasks/items/governance/FDEC-320-restore-published-dependency-projection'
$otherRequest = 'Tasks/version-requests/20261213T191739Z-FDEC-320.json'
$temp = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\', '/')
$fixture = Join-Path $temp ("fdec321-" + [guid]::NewGuid().ToString('N'))
if ([IO.Path]::GetDirectoryName($fixture) -cne $temp -or (Test-Path -LiteralPath $fixture)) {
    throw 'Unsafe fixture path'
}

function Invoke-FixtureGit([string[]]$Arguments) {
    & git -C $fixture @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Git fixture command failed: $Arguments" }
}

function Add-FixtureCommit([string]$Message, [string[]]$Paths) {
    Invoke-FixtureGit (@('add', '--') + $Paths)
    Invoke-FixtureGit @('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','--quiet','-m',$Message)
}

git -C $Root worktree add --quiet --detach $fixture $publication
if ($LASTEXITCODE -ne 0) { throw 'Cannot create disposable Git fixture' }
try {
    $state = & $validator -Root $fixture -AsObject
    if ($state['FDEC-021'].status -cne 'Done' -or $state['FDEC-021'].closure_history.Count -ne 1) {
        throw 'Published review did not project its original Done event'
    }

    $original = @{}
    foreach ($path in @($request,$first,$proof,$result)) {
        $file = Join-Path $fixture $path
        $original[$path] = [IO.File]::ReadAllBytes($file)
        [IO.File]::AppendAllText($file, "`nChanged fixture content.`n")
        try {
            Assert-Rejected { Get-AcceptedIndependentReviewRequest $fixture $publication } "Published FDEC-021 closure identity changed: $path"
        } finally { [IO.File]::WriteAllBytes($file,$original[$path]) }
    }

    $file = Join-Path $fixture $result
    [IO.File]::AppendAllText($file, "`nChanged fixture result.`n")
    Add-FixtureCommit 'Replace the published result' @($result)
    [IO.File]::WriteAllBytes($file,$original[$result])
    $changedHead = Invoke-FixtureGit @('rev-parse','HEAD')
    Assert-Rejected { Get-AcceptedIndependentReviewRequest $fixture $changedHead } "Published FDEC-021 closure identity changed: $result"
    [IO.File]::Delete($file)
    Add-FixtureCommit 'Remove the published result' @($result)
    $missingHead = Invoke-FixtureGit @('rev-parse','HEAD')
    Assert-Rejected { Get-AcceptedIndependentReviewRequest $fixture $missingHead } "Published FDEC-021 closure identity changed: $result"

    Invoke-FixtureGit @('checkout','--quiet','--detach',"$publication^")
    foreach ($path in $original.Keys) { [IO.File]::WriteAllBytes((Join-Path $fixture $path),$original[$path]) }
    $predecessor = Invoke-FixtureGit @('rev-parse','HEAD')
    Assert-Rejected { Get-AcceptedIndependentReviewRequest $fixture $predecessor } 'FDEC-021 first request lacks published ancestry'
    Add-FixtureCommit 'Copy exact artifacts into unpublished history' @($original.Keys)
    $unpublished = Invoke-FixtureGit @('rev-parse','HEAD')
    Assert-Rejected { Get-AcceptedIndependentReviewRequest $fixture $unpublished } 'FDEC-021 first request lacks published ancestry'

    Invoke-FixtureGit @('checkout','--quiet','--detach',$publication)
    $file = Join-Path $fixture $otherRequest
    $other = Read-RequestJson $file
    $other.verification = @($result)
    [IO.File]::WriteAllText($file,($other | ConvertTo-Json -Depth 8))
    Add-FixtureCommit 'Borrow the independent result in an unrelated request' @($otherRequest)
    Assert-Rejected { & $validator -Root $fixture -AsObject } 'Missing or escaping verification reference'
    $other.verification = @("$otherItem/evidence/closure-proof.json")
    [IO.File]::WriteAllText($file,($other | ConvertTo-Json -Depth 8))
    Add-FixtureCommit 'Use an unrelated request proof as its own evidence' @($otherRequest)
    Assert-Rejected { & $validator -Root $fixture -AsObject } 'Unverified closure evidence'
    Write-Output 'PASS: original review request reads, and tampered, unpublished and unrelated references fail closed'
} finally {
    git -C $Root worktree remove --force $fixture
    if ($LASTEXITCODE -ne 0) { throw "Cannot remove disposable Git fixture: $fixture" }
}
