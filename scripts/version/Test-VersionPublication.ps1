param([string]$ManagedFixture)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/VersionLedger.ps1"
$project = (Resolve-Path "$PSScriptRoot/../..").Path
$fixtureParent = Join-Path $project 'local'
if (!$ManagedFixture) {
    $null = [IO.Directory]::CreateDirectory($fixtureParent)
    $runner = @"
from pathlib import Path
import subprocess
import sys
import tempfile

script = Path(sys.argv[1])
with tempfile.TemporaryDirectory(prefix="fdec055-test-", dir=sys.argv[2]) as scratch:
    result = subprocess.run(
        ["powershell", "-NoProfile", "-File", str(script), "-ManagedFixture", scratch],
        check=False,
    )
if Path(scratch).exists():
    raise RuntimeError(f"Fixture cleanup failed: {scratch}")
sys.exit(result.returncode)
"@
    $runner | python - $PSCommandPath $fixtureParent
    if ($LASTEXITCODE -ne 0) { throw 'Managed version publication fixture failed' }
    return
}
$fixture = (Resolve-Path -LiteralPath $ManagedFixture).Path
if ((Split-Path $fixture) -cne $fixtureParent -or (Split-Path $fixture -Leaf) -cnotmatch '^fdec055-test-[a-z0-9_]{8}$' -or
    ((Get-Item -LiteralPath $fixture -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) -or
    @(Get-ChildItem -LiteralPath $fixture -Force).Count) {
    throw 'Expected an empty managed fixture under the project-local scratch directory'
}
$origin = (Join-Path $fixture 'origin.git').Replace('\','/')
$author = Join-Path $fixture 'author'
$publisher = Join-Path $fixture 'publisher'
$task = 'Tasks/items/governance/FDEC-901-fixture'
$expectedRequest = 'Tasks/version-requests/z-first.json'

function Assert-Equal($Actual, $Expected, [string]$Context) {
    if ($Actual -cne $Expected) { throw "$($Context): expected '$Expected', got '$Actual'" }
}

function Put-Fixture([string]$Path, [string]$Text, [switch]$Bom) {
    $file = Join-Path $author $Path
    $null = [IO.Directory]::CreateDirectory((Split-Path $file))
    [IO.File]::WriteAllText($file, $Text.Replace("`r`n","`n"), [Text.UTF8Encoding]::new([bool]$Bom))
}

function Commit-Fixture([string]$Message) {
    $null = Invoke-VersionGit add -A
    $null = Invoke-VersionGit -c user.name=Fixture -c user.email=fixture@example.invalid commit -m $Message
    Invoke-VersionGit rev-parse HEAD
}

function Publish-Fixture {
    $start = Invoke-VersionGit -C $publisher rev-parse HEAD
    $result = & "$publisher/scripts/version/Publish-Version.ps1" -DisposableCheckout -ExpectedOrigin $origin -AuthorizedGenesis $genesisCommit
    Assert-Equal (Invoke-VersionGit -C $publisher rev-parse HEAD) $start 'Disposable checkout HEAD'
    Assert-Equal @(Invoke-VersionGit -C $publisher status --porcelain).Count 0 'Disposable checkout cleanliness'
    $result
}

function Assert-FixtureRejection([string]$Expected, [string]$Genesis = $genesisCommit, [string]$Remote = $origin) {
    $before = Invoke-VersionGit --git-dir=$origin rev-parse refs/heads/main
    $head = Invoke-VersionGit -C $publisher rev-parse HEAD
    $failed = $false
    try { $null = & "$publisher/scripts/version/Publish-Version.ps1" -DisposableCheckout -ExpectedOrigin $Remote -AuthorizedGenesis $Genesis }
    catch {
        if ($_.Exception.Message -notmatch $Expected) { throw }
        $failed = $true
    }
    if (!$failed) { throw "Expected fixture failure: $Expected" }
    Assert-Equal (Invoke-VersionGit --git-dir=$origin rev-parse refs/heads/main) $before 'Rejected remote tip'
    Assert-Equal (Invoke-VersionGit -C $publisher rev-parse HEAD) $head 'Rejected checkout HEAD'
    Assert-Equal @(Invoke-VersionGit -C $publisher status --porcelain).Count 0 'Rejected checkout cleanliness'
}

function Fixture-Event([string]$Id, [string]$Event, [string]$Date, [string]$Status, [string]$Extra = '') {
    @"
---
schema: fdtasks-event/v3
event_id: $Event
task_id: $Id
event_type: status-changed
created_at: $Date
actor: fixture
base_revision: fixture
server_revision: null
$Extra
---

$Status.
"@
}

function Fixture-Binding([string]$Path) {
    @{ path = $Path; sha256 = (Get-FileHash -LiteralPath (Join-Path $author $Path)).Hash.ToLowerInvariant() }
}

function Add-FixtureClosure(
    [string]$Id, [string]$Type, [string]$RequestName, [string]$Time, [switch]$Bom,
    [string]$Epic = 'FDEC-EPIC-S001', [string]$ProofPath
) {
    $path = "Tasks/items/governance/$Id-fixture"
    if (!$ProofPath) {
        $ProofPath = "$path/evidence/verification.md"
        Put-Fixture $ProofPath 'Synthetic verification.'
    }
    $proof = [ordered]@{
        source_sha = (Invoke-VersionGit rev-parse HEAD)
        task_sha256 = (Get-FileHash (Join-Path $author "$path/TASK.md")).Hash.ToLowerInvariant()
        verification = @(Fixture-Binding $ProofPath)
    }
    $closure = "$path/evidence/closure.json"
    Put-Fixture $closure (ConvertTo-VersionJson $proof)
    $hash = (Get-FileHash (Join-Path $author $closure)).Hash.ToLowerInvariant()
    $binding = "closure_proof: evidence/closure.json`nclosure_proof_sha256: $hash"
    Put-Fixture "$path/events/$Time-closed.md" (Fixture-Event $Id "$Id-closed" "2026-11-22T00:00:$($Time)Z" 'InProgress -> Done' $binding)
    $request = [ordered]@{
        schema='fdtasks-version-request/v1'; request_id=$Id.ToLowerInvariant(); type=$Type
        epic_id=$Epic; work_item_id=$Id; summary='Checked <fixture> | successful'; verification=@($ProofPath)
    }
    Put-Fixture "$versionRequestDirectory/$RequestName.json" (ConvertTo-VersionJson $request) -Bom:$Bom
    $null = & "$author/scripts/validate_tasks/repository.ps1" -Root $author
    Commit-Fixture "Verified $Id closure"
}

$null = [IO.Directory]::CreateDirectory($author)
$versionRoot = $author
$null = Invoke-VersionGit init --bare --initial-branch=main $origin
$null = Invoke-VersionGit init --initial-branch=main
$null = Invoke-VersionGit config core.autocrlf false
$null = Invoke-VersionGit remote add origin $origin
$null = [IO.Directory]::CreateDirectory("$author/scripts/version")
Copy-Item -LiteralPath "$PSScriptRoot/Publish-Version.ps1","$PSScriptRoot/VersionLedger.ps1" -Destination "$author/scripts/version"
Copy-Item -LiteralPath "$project/scripts/validate_tasks" -Destination "$author/scripts/validate_tasks" -Recurse
Copy-Item -LiteralPath "$project/.gitattributes" -Destination $author
$null = [IO.Directory]::CreateDirectory("$author/scripts/build")
Copy-Item -LiteralPath "$project/scripts/build/workflow-policy.ps1" -Destination "$author/scripts/build"
# The real adapter requires hardwired published Git identities. The fixture
# has no corresponding historical objects. Keep the actual validator and
# request resolver and substitute only the absent historical catalog adapter.
$adapter = Join-Path $author 'scripts/validate_tasks/developer-adoption.ps1'
[IO.File]::AppendAllText($adapter, "`nfunction Get-AcceptedDeveloperAdoption { @{} }`n", $versionUtf8)
$developmentEpic = 'FDEC-EPIC-D001'
$developmentPath = "Tasks/epics/$developmentEpic"
foreach ($epic in 'FDEC-EPIC-S001', 'FDEC-EPIC-S002', $developmentEpic) {
    $members = switch ($epic) {
        'FDEC-EPIC-S001' { "- FDEC-901`n- FDEC-902`n- FDEC-903" }
        $developmentEpic { "- FDEC-904`n- FDEC-905" }
        default { '' }
    }
    Put-Fixture "Tasks/epics/$epic/EPIC.md" @"
---
schema: fdtasks-epic/v4
id: $epic
initial_status: Active
initial_dependencies: []
created_at: 2026-11-20T00:00:00Z
---

$members
"@
}
foreach ($definition in @(
    @('FDEC-901','Task','FDEC-EPIC-S001','[]'),
    @('FDEC-902','Bug','FDEC-EPIC-S001','[]'),
    @('FDEC-903','Correction','FDEC-EPIC-S001','[]'),
    @('FDEC-904','Task',$developmentEpic,'[]'),
    @('FDEC-905','Task',$developmentEpic,'[FDEC-904]')
)) {
    $id, $type, $parent, $dependencies = $definition
    Put-Fixture "Tasks/items/governance/$id-fixture/TASK.md" @"
---
schema: fdtasks-spec/v3
id: $id
type: $type
epic_id: $parent
size: medium
initial_status: InProgress
initial_dependencies: $dependencies
created_at: 2026-11-20T00:00:00Z
atomicity:
  outcomes: ["Fixture"]
  packets: ["Fixture"]
  independent_acceptance: false
  boundary_reason: One fixture.
---

| AC-01 | Fixture |
| AC-02 | Fixture |
"@
}
Put-Fixture 'Tasks/policy/upstream-5.6.md' 'Synthetic pinned policy for the disposable Epic closure fixture.'
$policy = (Fixture-Binding 'Tasks/policy/upstream-5.6.md').sha256
Put-Fixture 'Tasks/policy/adoption-5.6.json' (ConvertTo-VersionJson @{ policy_sha256 = $policy })
$initial = Commit-Fixture 'Create synthetic FDEC catalog'
$null = Invoke-VersionGit push origin HEAD:refs/heads/main
$null = Invoke-VersionGit worktree add --detach $publisher $initial

Assert-FixtureRejection 'Missing owner-accepted' $initial
Assert-FixtureRejection 'Expected origin must be' $initial "$origin-unrelated"

$genesisEvidence = "$task/evidence/authorization.md"
$genesis = [ordered]@{
    schema='fdtasks-version-event/v1'; sequence=0; version='1.2.3.8'; type='adoption'; epic_id='MIGRATION'; work_item_id=''
    summary='Synthetic approved ledger baseline'; verification=@($genesisEvidence)
}
Put-Fixture $genesisEvidence 'Synthetic owner authorization for the fixture only.'
Put-Fixture $versionGenesisPath (ConvertTo-VersionJson $genesis)
Put-Fixture $versionStatePath (ConvertTo-VersionJson (ConvertTo-VersionState $genesis.version 0))
Put-Fixture $versionHistoryPath (ConvertTo-VersionHistory @($genesis))
$genesisCommit = Commit-Fixture 'Accept synthetic ledger baseline'
$null = Invoke-VersionGit push origin HEAD:refs/heads/main
Assert-FixtureRejection 'differs from the authorized commit' $initial

$null = Add-FixtureClosure 'FDEC-901' 'task_closed' 'z-first' '01' -Bom
$null = Add-FixtureClosure 'FDEC-902' 'bug_closed' 'a-second' '02'
$third = Add-FixtureClosure 'FDEC-903' 'correction_closed' 'm-third' '03'
$null = Invoke-VersionGit push origin HEAD:refs/heads/main
$thirdTree = Invoke-VersionGit rev-parse "$third^{tree}"
# Advance main during the allocator's push and include its candidate only as
# a side parent. Keeping the old tree makes first-parent replay necessary.
$hook = Join-Path $author '.git/hooks/pre-push'
$env:FDEC_VERSION_FIXTURE_ORIGIN = $origin
$env:FDEC_VERSION_FIXTURE_AUTHOR_GIT = (Join-Path $author '.git').Replace([IO.Path]::DirectorySeparatorChar,[char]'/')
$env:FDEC_VERSION_FIXTURE_PUSH_BASE = $third
$hookBody = @'
#!/bin/sh
set -e
read -r ref candidate target base
if test "$base" = "$FDEC_VERSION_FIXTURE_PUSH_BASE"; then
    git --git-dir="$FDEC_VERSION_FIXTURE_AUTHOR_GIT" update-ref refs/heads/fixture-side-candidate "$candidate"
    git --git-dir="$FDEC_VERSION_FIXTURE_ORIGIN" fetch --no-tags "$FDEC_VERSION_FIXTURE_AUTHOR_GIT" refs/heads/fixture-side-candidate
    tree=$(git --git-dir="$FDEC_VERSION_FIXTURE_ORIGIN" rev-parse "$base^{tree}")
    competing=$(git --git-dir="$FDEC_VERSION_FIXTURE_ORIGIN" -c user.name=Fixture -c user.email=fixture@example.invalid \
        commit-tree "$tree" -p "$base" -p "$candidate" -m 'Concurrent main advance')
    git --git-dir="$FDEC_VERSION_FIXTURE_ORIGIN" update-ref refs/heads/main "$competing" "$base"
fi
'@
[IO.File]::WriteAllText($hook, ($hookBody.Replace("`r`n", "`n") + "`n"), $versionUtf8)
$firstResult = Publish-Fixture
[IO.File]::Delete($hook)
Assert-Equal $firstResult.version '1.2.3.11' 'Three item transitions'
Assert-Equal $firstResult.allocated 3 'Allocated closures'
$allocated = $firstResult.revision
Assert-Equal (Invoke-VersionGit --git-dir=$origin rev-parse refs/heads/main) $allocated 'Exact remote allocation'
$competing = Invoke-VersionGit --git-dir=$origin rev-parse "$allocated^"
Assert-Equal (Invoke-VersionGit --git-dir=$origin rev-parse "$competing^1") $third 'Competing first-parent base'
Assert-Equal (Invoke-VersionGit --git-dir=$origin rev-parse "$competing^{tree}") $thirdTree 'Competing commit discards the side allocation'
$sideCandidate = Invoke-VersionGit --git-dir=$origin rev-parse "$competing^2"
if ($sideCandidate -ceq $allocated) { throw 'Allocator accepted a side-parent-only publication' }
Assert-Equal @(Invoke-VersionGit --git-dir=$origin diff-tree --no-commit-id --name-only -r $allocated).Count 5 'Only generated ledger paths'
'PASS: allocator refreshed after a competing merge discarded its side-parent candidate'

$event = (Invoke-VersionGit --git-dir=$origin show "$($allocated):$versionEventDirectory/00000001-fdec-901.json") -join "`n" | ConvertFrom-Json
Assert-Equal $event.request_file $expectedRequest 'Git publication order'
Assert-Equal $event.request_sha256 (Get-FileHash (Join-Path $author $expectedRequest)).Hash.ToLowerInvariant() 'Exact BOM request hash'
$history = (Invoke-VersionGit --git-dir=$origin show "$($allocated):$versionHistoryPath") -join "`n"
if ($history -notmatch '&lt;fixture&gt; \\\|') { throw 'Changelog text was not escaped' }
$repeat = Publish-Fixture
Assert-Equal $repeat.revision $allocated 'Idempotent remote head'
Assert-Equal $repeat.allocated 0 'Idempotent replay'

$null = Invoke-VersionGit fetch --no-tags origin main
$null = Invoke-VersionGit merge --ff-only $allocated
Put-Fixture "$task/events/04-reopened.md" (Fixture-Event 'FDEC-901' 'fixture-reopen' '2026-11-22T00:00:04Z' 'Done -> InProgress')
Put-Fixture "$task/events/05-reclosed.md" (Fixture-Event 'FDEC-901' 'fixture-reclose' '2026-11-22T00:00:05Z' 'InProgress -> Done')
$reclosed = Commit-Fixture 'Reclose the same item'
$null = Invoke-VersionGit push origin HEAD:refs/heads/main
$repeat = Publish-Fixture
Assert-Equal $repeat.allocated 0 'Reclosure keeps first request identity'
Assert-Equal $repeat.revision $reclosed 'Idempotent reclosure publication'

$original = Get-Content -LiteralPath (Join-Path $author $expectedRequest) -Raw | ConvertFrom-Json
$original.request_id = 'duplicate-item'
Put-Fixture "$versionRequestDirectory/duplicate.json" (ConvertTo-VersionJson $original)
$bad = Commit-Fixture 'Synthetic duplicate closure'
$null = Invoke-VersionGit push origin HEAD:refs/heads/main
Assert-FixtureRejection 'Invalid closed item request'
$null = Invoke-VersionGit --git-dir=$origin update-ref refs/heads/main $reclosed $bad
$null = Invoke-VersionGit switch --detach $reclosed

Put-Fixture $versionHistoryPath 'Tampered projection.'
$bad = Commit-Fixture 'Synthetic corrupt projection'
$null = Invoke-VersionGit push origin HEAD:refs/heads/main
Assert-FixtureRejection 'Version history does not match'
$null = Invoke-VersionGit --git-dir=$origin update-ref refs/heads/main $reclosed $bad
$null = Invoke-VersionGit switch --detach $reclosed

$original.type = 'major_changed'
$original.work_item_id = 'synthetic-major'
Put-Fixture "$versionRequestDirectory/major.json" (ConvertTo-VersionJson $original)
$bad = Commit-Fixture 'Synthetic unauthorized major request'
$null = Invoke-VersionGit push origin HEAD:refs/heads/main
Assert-FixtureRejection 'Release/major requests require'
$null = Invoke-VersionGit --git-dir=$origin update-ref refs/heads/main $reclosed $bad
$null = Invoke-VersionGit switch --detach $reclosed

$null = Invoke-VersionGit rm $expectedRequest
$bad = Commit-Fixture 'Synthetic deleted immutable request'
$null = Invoke-VersionGit push origin HEAD:refs/heads/main
Assert-FixtureRejection 'modified, moved or removed'
$null = Invoke-VersionGit --git-dir=$origin update-ref refs/heads/main $reclosed $bad
$null = Invoke-VersionGit switch --detach $reclosed

Put-Fixture "$task/events/06-fractional.md" (Fixture-Event 'FDEC-901' 'fixture-fractional' '2026-11-22T00:00:06.001Z' 'Done -> InProgress')
$bad = Commit-Fixture 'Synthetic unaccepted fractional timestamp'
$null = Invoke-VersionGit push origin HEAD:refs/heads/main
Assert-FixtureRejection 'chronology timestamp'
$null = Invoke-VersionGit --git-dir=$origin update-ref refs/heads/main $reclosed $bad
$null = Invoke-VersionGit switch --detach $reclosed

$gatePath = 'Tasks/items/governance/FDEC-904-fixture/evidence/result.json'
$reviewPath = 'Tasks/items/governance/FDEC-905-fixture/evidence/reconciliation.json'
$round = "$developmentPath/reviews/R001"
$testedTree = Invoke-VersionGit rev-parse "$reclosed^{tree}"
Put-Fixture $gatePath (ConvertTo-VersionJson @{
    schema='fdec-gate-result/v1'; task_id='FDEC-904'; epic_id=$developmentEpic; result='PASS'; exit_code=0
    candidate_sha=$reclosed; candidate_tree=$testedTree; policy_sha256=$policy
})
$null = Add-FixtureClosure 'FDEC-904' 'task_closed' 'FDEC-904' '10' -Epic $developmentEpic -ProofPath $gatePath
$identity = @"
review_id: R001
review_task_id: FDEC-905
epic_id: $developmentEpic
candidate_sha: $reclosed
candidate_tree: $testedTree
policy_sha256: $policy
gate_result_sha256: $((Fixture-Binding $gatePath).sha256)
"@
Put-Fixture "$round/REQUEST.md" "---`nschema: fdec-independent-review-request/v1`n$identity`n---`nSynthetic request."
Put-Fixture "$round/RESULT.md" "---`nschema: fdec-independent-review-result/v1`n$identity`nreviewer: independent-fixture`nresult: Accepted`n---`nSynthetic result."
Put-Fixture $reviewPath (ConvertTo-VersionJson @{
    schema='fdec-review-reconciliation/v1'; task_id='FDEC-905'; result='Accepted'; candidate_sha=$reclosed
    artifacts=@(Fixture-Binding "$round/RESULT.md")
})
$reviewed = Add-FixtureClosure 'FDEC-905' 'task_closed' 'FDEC-905' '11' -Epic $developmentEpic -ProofPath $reviewPath
$records = & "$author/scripts/validate_tasks/repository.ps1" -Root $author -AsObject
$verification = "$developmentPath/evidence/verification.md"
Put-Fixture $verification 'Synthetic development Epic verification.'
$proof = [ordered]@{
    schema='fdec-epic-closure/v1'; epic_id=$developmentEpic; source_sha=$reviewed
    candidate_sha=$reclosed; candidate_tree=$testedTree; policy_sha256=$policy; gate_task_id='FDEC-904'; review_task_id='FDEC-905'
    gate_result=(Fixture-Binding $gatePath); review_result=(Fixture-Binding "$round/RESULT.md")
    epic_state=@($records[$developmentEpic].state_paths | ForEach-Object {
        Fixture-Binding $_.Substring($author.Length+1).Replace([IO.Path]::DirectorySeparatorChar,[char]'/')
    })
    members=@(foreach ($id in $records[$developmentEpic].members) {
        @{id=$id; state=@($records[$id].state_paths | ForEach-Object {
            Fixture-Binding $_.Substring($author.Length+1).Replace([IO.Path]::DirectorySeparatorChar,[char]'/')
        })}
    })
    verification=@(Fixture-Binding $verification)
}
$proofPath = "$developmentPath/evidence/closure.json"
Put-Fixture $proofPath (ConvertTo-VersionJson $proof)
$binding = "closure_proof: evidence/closure.json`nclosure_proof_sha256: $((Fixture-Binding $proofPath).sha256)"
Put-Fixture "$developmentPath/events/closed.md" (Fixture-Event $developmentEpic 'fixture-epic-closed' '2026-11-22T00:00:12Z' 'Active -> Done' $binding)
Put-Fixture "$versionRequestDirectory/$developmentEpic.json" (ConvertTo-VersionJson @{
    schema='fdtasks-version-request/v1'; request_id='fixture-epic'; type='epic_closed'
    epic_id=$developmentEpic; work_item_id=$developmentEpic; summary='Synthetic verified Epic'; verification=@($verification)
})
$null = & "$author/scripts/validate_tasks/repository.ps1" -Root $author
$epicClosure = Commit-Fixture 'Verified development Epic closure'
$null = Invoke-VersionGit push origin HEAD:refs/heads/main
$epicResult = Publish-Fixture
Assert-Equal $epicResult.version '1.2.4.0' 'Development Epic resets item counter'
Assert-Equal $epicResult.allocated 3 'Remaining two items and development Epic'
Assert-Equal (Invoke-VersionGit --git-dir=$origin rev-parse "$($epicResult.revision)^") $epicClosure 'Epic allocation parent'
$epicEvent = (Invoke-VersionGit --git-dir=$origin show "$($epicResult.revision):$versionEventDirectory/00000006-fixture-epic.json") -join "`n" | ConvertFrom-Json
Assert-Equal $epicEvent.type 'epic_closed' 'Persisted Epic transition'
Assert-Equal $epicEvent.version '1.2.4.0' 'Persisted Epic reset'
Assert-Equal (Publish-Fixture).allocated 0 'Idempotent Epic replay'

'PASS: local item and Epic allocation, concurrent refresh, idempotent reclosure, publication order, exact Git identities and fail-closed boundaries'
