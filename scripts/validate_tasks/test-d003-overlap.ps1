param(
    [string]$Root,
    [Parameter(Mandatory=$true)][string]$FixtureRoot
)
$ErrorActionPreference = 'Stop'
if (!$Root) { $Root = (Resolve-Path "$PSScriptRoot/../..").Path }
. "$Root/scripts/validate_tasks/identity.ps1"
. "$Root/scripts/validate_tasks/developer-adoption.ps1"
$pair = @(@{id='FDEC-EPIC-D003'}, @{id='FDEC-EPIC-D004'})
$triple = @($pair) + @{id='FDEC-EPIC-D005'}
$parent = @{id='FDEC-EPIC-D003'}
foreach ($set in @($pair, $triple)) {
    foreach ($taskId in 'FDEC-087','FDEC-260') {
        foreach ($action in 'claim','dispatch','resume','execute','close') {
            if (!(Test-ApprovedD003Continuation $Root $taskId $action $parent $set)) { throw "Approved $taskId $action rejected" }
        }
    }
}
if (Test-ApprovedD003Continuation $Root 'FDEC-260' 'execute' @{id='FDEC-EPIC-D004'} $triple) { throw 'Wrong parent admitted' }
if (Test-ApprovedD003Continuation $Root 'FDEC-260' 'execute' $parent (@($triple)+@{id='FDEC-EPIC-D006'})) { throw 'Extra active Epic admitted' }
if (Test-ApprovedD003Continuation $Root 'FDEC-260' 'execute' $parent @(@{id='FDEC-EPIC-D003'},@{id='FDEC-EPIC-D005'})) { throw 'Unapproved pair admitted' }
if (Test-ApprovedD003Continuation $Root 'FDEC-EPIC-D003' 'close' $parent $triple) { throw 'Epic admitted as task' }
if (Test-ApprovedD003Continuation $Root 'FDEC-260' 'publish' $parent $triple) { throw 'Unknown action admitted' }
if (Test-ApprovedD003Continuation ([IO.Path]::GetTempPath()) 'FDEC-260' 'execute' $parent $triple) { throw 'Missing owner authority admitted' }
$oldBinding = (Get-Item Function:\Test-IdentityBinding).ScriptBlock
function Test-IdentityBinding([string]$Root,[string]$Path,[string]$Expected) {
    if ($Path -like '*owner-python-overlap.md' -or $Path -like '*codex-scope-amended-26e6f997.md') { return $false }
    return (& $oldBinding $Root $Path $Expected)
}
try { if (Test-ApprovedD003Continuation $Root 'FDEC-260' 'execute' $parent $triple) { throw 'Changed owner authority admitted' } }
finally { Set-Item Function:\Test-IdentityBinding $oldBinding }
if (Test-ApprovedRustExecution $Root 'FDEC-026' 'close' @{id='FDEC-EPIC-D004'} $triple) { throw 'D004 close relaxed' }
if (Test-ApprovedPythonExecution $Root 'FDEC-032' 'close' @{id='FDEC-EPIC-D005'} $triple) { throw 'D005 close relaxed' }
Write-Output 'PASS: owner-bound D003 helper, action and parent negatives; previous closure boundaries'

# Retain the explicitly named isolated public-record fixture for inspection;
# never overwrite or delete an existing path. It contains synthetic evidence.
if (Test-Path -LiteralPath $FixtureRoot) { throw 'Fixture destination already exists' }
git clone --quiet --shared --no-hardlinks -- "$Root" "$FixtureRoot"
if ($LASTEXITCODE -ne 0) { throw 'Cannot create isolated validator fixture' }
Copy-Item "$Root/scripts/validate_tasks/developer-adoption.ps1" "$FixtureRoot/scripts/validate_tasks/developer-adoption.ps1" -Force
Copy-Item "$Root/scripts/validate_tasks/admission.ps1" "$FixtureRoot/scripts/validate_tasks/admission.ps1" -Force
. "$FixtureRoot/scripts/validate_tasks/source-state.ps1"
. "$FixtureRoot/scripts/validate_tasks/acceptance-matrix.ps1"
. "$FixtureRoot/scripts/validate_tasks/identity-migrations.ps1"
. "$FixtureRoot/scripts/validate_tasks/readiness-events.ps1"
$records=& "$FixtureRoot/scripts/validate_tasks/repository.ps1" -Root $FixtureRoot -AsObject
if ($records['FDEC-EPIC-D003'].status -cne 'Active' -or $records['FDEC-EPIC-D005'].status -cne 'Active') { throw 'Unexpected projected fixture state' }
$taskRel='Tasks/items/ai/FDEC-260-private-pilot-decision-package'
$task=Join-Path $FixtureRoot $taskRel
function Bind([object[]]$paths) {
    @($paths | Select-Object -Unique | ForEach-Object {
        $rel=$_.Replace('\','/')
        if ([IO.Path]::IsPathRooted($_)) { $rel=$_.Substring($FixtureRoot.Length+1).Replace('\','/') }
        @{path=$rel;sha256=(Get-IdentityHash (Join-Path $FixtureRoot $rel))}
    })
}
$rules=@('AGENTS.md','DEVELOPMENT.md','Tasks/AGENTS.md','Tasks/policy/checkout-identities-076.json','Tasks/developer-policy.json','Tasks/FDTasks_5_7_ADOPTION.md','Tasks/tasks_file_structure_v5_7.md')
$epicPaths=@($records.Values | Where-Object {$_.epic} | ForEach-Object {$_.state_paths})
$migrationPaths=@(Get-ChildItem "$FixtureRoot/Tasks/migrations" -Filter '*.json' | ForEach-Object {Get-MigrationPaths $FixtureRoot $_.FullName})
$effective=Get-EffectiveCriteria $FixtureRoot $task
$matrix=@(foreach($row in $effective.rows) { @{id=$row.id;criterion_sha256=$row.criterion_sha256;scenario=$row.criterion;level='Synthetic fixture';command='synthetic';environment='isolated local clone';expected='decision matches owner-authorized task scheduling'} })
New-Item -ItemType Directory "$task/evidence" -Force | Out-Null
[IO.File]::WriteAllText("$task/evidence/synthetic-verification.txt", "Synthetic validator test only; no task closure.`n", [Text.UTF8Encoding]::new($false))
$ready=@{semantic_review='accepted';task_sha256=(Get-IdentityHash "$task/TASK.md");policy_sha256='ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403';source_sha=(git -C $FixtureRoot rev-parse HEAD);source_state_algorithm='fdec-source-state/v1';source_state_sha256=(Get-SourceState $FixtureRoot 'FDEC-260');atomicity=@{outcomes=@('Synthetic authorized D003 task');packets=@('Synthetic implementation');independent_acceptance=$false;boundary_reason='One synthetic test boundary'};allowed_paths=@($taskRel);rule_sources=(Bind $rules);dependency_revisions=(Bind @($records['FDEC-EPIC-D002'].state_paths));epic_state_evidence=(Bind $epicPaths);migration_revisions=(Bind $migrationPaths);criteria_revisions=@($effective.revisions);matrix=$matrix;verification=(Bind @("$taskRel/evidence/synthetic-verification.txt"))}
[IO.File]::WriteAllText("$task/evidence/synthetic-readiness.json",(($ready | ConvertTo-Json -Depth 30)+"`n"),[Text.UTF8Encoding]::new($false))
Write-ReadinessAcceptance $FixtureRoot $taskRel 'evidence/synthetic-readiness.json' 'synthetic-test'
foreach ($action in 'claim','dispatch','resume','execute','close') {
    & "$FixtureRoot/scripts/validate_tasks/admission.ps1" -Root $FixtureRoot -TaskId 'FDEC-260' -ReadinessFile 'evidence/synthetic-readiness.json' -Action $action
    Write-Output "PASS: actual $action admission for FDEC-260"
}
$ready.Remove('verification')
[IO.File]::WriteAllText("$task/evidence/synthetic-no-proof.json",(($ready | ConvertTo-Json -Depth 30)+"`n"),[Text.UTF8Encoding]::new($false))
Write-ReadinessAcceptance $FixtureRoot $taskRel 'evidence/synthetic-no-proof.json' 'synthetic-test'
$rejected=$false
try { & "$FixtureRoot/scripts/validate_tasks/admission.ps1" -Root $FixtureRoot -TaskId 'FDEC-260' -ReadinessFile 'evidence/synthetic-no-proof.json' -Action close }
catch { if ($_.Exception.Message -like 'Closure requires verification evidence*') { $rejected=$true } else { throw } }
if (!$rejected) { throw 'Close without verification unexpectedly passed' }
Write-Output 'PASS: actual close requires task-local verification; fixture retained'
