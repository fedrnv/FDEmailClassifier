param([Parameter(Mandatory=$true)][string]$FixtureRoot)
$ErrorActionPreference='Stop'
. "$FixtureRoot/scripts/validate_tasks/identity.ps1"
. "$FixtureRoot/scripts/validate_tasks/source-state.ps1"
. "$FixtureRoot/scripts/validate_tasks/acceptance-matrix.ps1"
. "$FixtureRoot/scripts/validate_tasks/identity-migrations.ps1"
. "$FixtureRoot/scripts/validate_tasks/readiness-events.ps1"
$initial=& "$FixtureRoot/scripts/validate_tasks/repository.ps1" -Root $FixtureRoot -AsObject
if ($initial['FDEC-087'].status -in 'Done','Cancelled' -or $initial['FDEC-025'].status -in 'Done','Cancelled') { throw 'Unexpected synthetic dependency fixture state' }
foreach ($dependency in @($initial['FDEC-087'].dependencies) + @($initial['FDEC-EPIC-D003'].dependencies)) {
    if ($initial[$dependency].status -ne 'Done') { throw "Original fixture dependency is not Done: $dependency" }
}
$first='Tasks/items/ai/FDEC-260-private-pilot-decision-package'
$event=@"
---
schema: fdtasks-event/v3
event_id: $([guid]::NewGuid())
task_id: FDEC-260
event_type: dependency-added
created_at: $([DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ss.fffZ'))
actor: synthetic-test
base_revision: "$(git -C $FixtureRoot rev-parse HEAD)"
server_revision: null
---

Add FDEC-087 as a synthetic unfinished dependency.
"@
[IO.File]::WriteAllText((Join-Path $FixtureRoot "$first/events/20990101T000000001Z-synthetic-dependency.md"),$event+"`n",[Text.UTF8Encoding]::new($false))
Write-ReadinessAcceptance $FixtureRoot $first 'evidence/synthetic-readiness.json' 'synthetic-test'
$rejected=$false
try { & "$FixtureRoot/scripts/validate_tasks/admission.ps1" -Root $FixtureRoot -TaskId 'FDEC-260' -ReadinessFile 'evidence/synthetic-readiness.json' -Action execute }
catch { if ($_.Exception.Message -like 'Dependency not Done: FDEC-087*') { $rejected=$true } else { throw } }
if (!$rejected) { throw 'Unfinished task dependency was accepted' }
Write-Output 'PASS: actual D003 admission rejects an unfinished task dependency'

# Add an unfinished parent dependency only in the retained isolated fixture.
$event=@"
---
schema: fdtasks-event/v3
event_id: $([guid]::NewGuid())
task_id: FDEC-EPIC-D003
event_type: dependency-added
created_at: $([DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ss.fffZ'))
actor: synthetic-test
base_revision: "$(git -C $FixtureRoot rev-parse HEAD)"
server_revision: null
---

Add FDEC-025 as a synthetic unfinished parent dependency.
"@
[IO.File]::WriteAllText((Join-Path $FixtureRoot 'Tasks/epics/FDEC-EPIC-D003/events/20990101T000000002Z-synthetic-parent-dependency.md'),$event+"`n",[Text.UTF8Encoding]::new($false))
$records=& "$FixtureRoot/scripts/validate_tasks/repository.ps1" -Root $FixtureRoot -AsObject
$taskRel='Tasks/items/ai/FDEC-087-apple-silicon-mlx-training-handoff'
$task=Join-Path $FixtureRoot $taskRel
function Bind([object[]]$paths) {
    @($paths | Select-Object -Unique | ForEach-Object {
        $rel=$_.Replace('\','/')
        if ([IO.Path]::IsPathRooted($_)) { $rel=$_.Substring($FixtureRoot.Length+1).Replace('\','/') }
        @{path=$rel;sha256=(Get-IdentityHash (Join-Path $FixtureRoot $rel))}
    })
}
$rules=@('AGENTS.md','DEVELOPMENT.md','Tasks/AGENTS.md','Tasks/policy/checkout-identities-076.json','Tasks/developer-policy.json','Tasks/FDTasks_5_7_ADOPTION.md','Tasks/tasks_file_structure_v5_7.md') + @($records['FDEC-087'].dependency_rule_paths)
$epicPaths=@($records.Values | Where-Object {$_.epic} | ForEach-Object {$_.state_paths})
$migrationPaths=@(Get-ChildItem "$FixtureRoot/Tasks/migrations" -Filter '*.json' | ForEach-Object {Get-MigrationPaths $FixtureRoot $_.FullName})
$effective=Get-EffectiveCriteria $FixtureRoot $task
$matrix=@(foreach($row in $effective.rows) { @{id=$row.id;criterion_sha256=$row.criterion_sha256;scenario=$row.criterion;level='Synthetic fixture';command='synthetic';environment='isolated local clone';expected='unfinished parent dependency is rejected'} })
$dependencyPaths=@(foreach($dependency in @($records['FDEC-087'].dependencies)+@($records['FDEC-EPIC-D003'].dependencies)) { $records[$dependency].state_paths })
$ready=@{semantic_review='accepted';task_sha256=(Get-IdentityHash "$task/TASK.md");policy_sha256='ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403';source_sha=(git -C $FixtureRoot rev-parse HEAD);source_state_algorithm='fdec-source-state/v1';source_state_sha256=(Get-SourceState $FixtureRoot 'FDEC-087');atomicity=@{outcomes=@('Synthetic authorized D003 task');packets=@('Synthetic implementation');independent_acceptance=$false;boundary_reason='One synthetic test boundary'};allowed_paths=@($taskRel);rule_sources=(Bind $rules);dependency_revisions=(Bind $dependencyPaths);epic_state_evidence=(Bind $epicPaths);migration_revisions=(Bind $migrationPaths);criteria_revisions=@($effective.revisions);matrix=$matrix}
[IO.File]::WriteAllText("$task/evidence/synthetic-parent-readiness.json",(($ready | ConvertTo-Json -Depth 30)+"`n"),[Text.UTF8Encoding]::new($false))
Write-ReadinessAcceptance $FixtureRoot $taskRel 'evidence/synthetic-parent-readiness.json' 'synthetic-test'
$rejected=$false
try { & "$FixtureRoot/scripts/validate_tasks/admission.ps1" -Root $FixtureRoot -TaskId 'FDEC-087' -ReadinessFile 'evidence/synthetic-parent-readiness.json' -Action execute }
catch { if ($_.Exception.Message -like 'Dependency not Done: FDEC-025*') { $rejected=$true } else { throw } }
if (!$rejected) { throw 'Unfinished parent dependency was accepted' }
Write-Output 'PASS: actual D003 admission rejects an unfinished parent dependency'
