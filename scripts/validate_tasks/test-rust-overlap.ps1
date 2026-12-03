param([string]$Root = (Resolve-Path "$PSScriptRoot/../..").Path)
$ErrorActionPreference = 'Stop'
. "$Root/scripts/validate_tasks/identity.ps1"
. "$Root/scripts/validate_tasks/developer-adoption.ps1"
$pair = @(@{id='FDEC-EPIC-D003'}, @{id='FDEC-EPIC-D004'})
$triple = @($pair) + @{id='FDEC-EPIC-D005'}
$pythonPair = @(@{id='FDEC-EPIC-D004'}, @{id='FDEC-EPIC-D005'})
$parent = @{id='FDEC-EPIC-D004'}
foreach ($set in @($pair, $pythonPair, $triple)) {
    foreach ($taskId in 'FDEC-022','FDEC-023','FDEC-024','FDEC-025','FDEC-026','FDEC-253') {
        foreach ($action in 'claim','dispatch','resume','execute') {
            if (!(Test-ApprovedRustExecution $Root $taskId $action $parent $set)) { throw "Approved $taskId $action rejected" }
        }
        if (Test-ApprovedRustExecution $Root $taskId 'close' $parent $set) { throw 'Closure incorrectly deferred' }
    }
}
foreach ($taskId in 'FDEC-027','FDEC-028','FDEC-032','FDEC-999') {
    if (Test-ApprovedRustExecution $Root $taskId 'execute' $parent $triple) { throw 'Unapproved task admitted' }
}
if (Test-ApprovedRustExecution $Root 'FDEC-026' 'execute' @{id='FDEC-EPIC-D005'} $triple) { throw 'Wrong parent admitted' }
if (Test-ApprovedRustExecution $Root 'FDEC-026' 'execute' $parent (@($triple) + @{id='FDEC-EPIC-D006'})) { throw 'Unapproved Epic admitted' }
if (Test-ApprovedRustExecution ([IO.Path]::GetTempPath()) 'FDEC-026' 'execute' $parent $triple) { throw 'Unpublished authority admitted' }
$oldBinding = (Get-Item Function:\Test-IdentityBinding).ScriptBlock
function Test-IdentityBinding([string]$Root,[string]$Path,[string]$Expected) {
    if ($Path -like '*owner-python-overlap.md' -or $Path -like '*codex-scope-amended-26e6f997.md') { return $false }
    return (& $oldBinding $Root $Path $Expected)
}
try { if (Test-ApprovedRustExecution $Root 'FDEC-026' 'execute' $parent $triple) { throw 'Modified authority admitted' } }
finally { Set-Item Function:\Test-IdentityBinding $oldBinding }
if (!(Test-ApprovedPythonExecution $Root 'FDEC-032' 'resume' @{id='FDEC-EPIC-D005'} $triple)) { throw 'Python exception changed' }
if (Test-ApprovedPythonExecution $Root 'FDEC-032' 'close' @{id='FDEC-EPIC-D005'} $triple) { throw 'Python closure incorrectly deferred' }
Write-Output 'PASS: approved identities/actions, authority and negative boundaries including Python'

# Isolated actual repository/admission entry points. The clone has the exact
# published owner decisions in HEAD; only its own synthetic task event and
# current candidate scripts are modified. No private data or real model.
$temp = Join-Path ([IO.Path]::GetTempPath()) ('fdec257-check-' + [guid]::NewGuid().ToString('N'))
try {
    git clone --quiet --shared --no-hardlinks -- "$Root" "$temp"
    if ($LASTEXITCODE -ne 0) { throw 'Cannot create isolated validator fixture' }
    Copy-Item "$Root/scripts/validate_tasks/developer-adoption.ps1" "$temp/scripts/validate_tasks/developer-adoption.ps1" -Force
    Copy-Item "$Root/scripts/validate_tasks/admission.ps1" "$temp/scripts/validate_tasks/admission.ps1" -Force
    . "$temp/scripts/validate_tasks/source-state.ps1"
    . "$temp/scripts/validate_tasks/acceptance-matrix.ps1"
    . "$temp/scripts/validate_tasks/identity-migrations.ps1"
    . "$temp/scripts/validate_tasks/readiness-events.ps1"
    $records = & "$temp/scripts/validate_tasks/repository.ps1" -Root $temp -AsObject
    if ($records['FDEC-EPIC-D005'].status -cne 'Active') { throw 'Actual repository projection rejected the owner decisions' }
    Write-Output 'PASS: actual repository projection accepts the authorized active state'
    $taskRel='Tasks/items/foundation/FDEC-026-safe-concurrent-inference'
    $task=Join-Path $temp $taskRel
    function Bind([object[]]$paths) {
        @($paths | Select-Object -Unique | ForEach-Object {
            $rel=$_.Replace('\','/')
            if ([IO.Path]::IsPathRooted($_)) { $rel=$_.Substring($temp.Length+1).Replace('\','/') }
            @{path=$rel;sha256=(Get-IdentityHash (Join-Path $temp $rel))}
        })
    }
    $rules=@('AGENTS.md','DEVELOPMENT.md','Tasks/AGENTS.md','Tasks/policy/checkout-identities-076.json','Tasks/developer-policy.json','Tasks/FDTasks_5_7_ADOPTION.md','Tasks/tasks_file_structure_v5_7.md')
    $epicPaths=@($records.Values | Where-Object {$_.epic} | ForEach-Object {$_.state_paths})
    $migrationPaths=@(Get-ChildItem "$temp/Tasks/migrations" -Filter '*.json' | ForEach-Object {Get-MigrationPaths $temp $_.FullName})
    $effective=Get-EffectiveCriteria $temp $task
    $matrix=@(foreach($row in $effective.rows) { @{id=$row.id;criterion_sha256=$row.criterion_sha256;scenario=$row.criterion;level='Synthetic fixture';command='synthetic';environment='isolated local clone';expected='decision matches the authorized action'} })
    New-Item -ItemType Directory "$task/evidence" -Force | Out-Null
    $ready=@{semantic_review='accepted';task_sha256=(Get-IdentityHash "$task/TASK.md");policy_sha256='ddb4f644496956b9fd2ba45752a62e3fd6800412ef477aeb882f4214c46a8403';source_sha=(git -C $temp rev-parse HEAD);source_state_algorithm='fdec-source-state/v1';source_state_sha256=(Get-SourceState $temp 'FDEC-026');atomicity=@{outcomes=@('Synthetic authorized runtime');packets=@('Synthetic implementation');independent_acceptance=$false;boundary_reason='One synthetic test boundary'};allowed_paths=@('crates/core/src/runtime',$taskRel);rule_sources=(Bind $rules);dependency_revisions=(Bind @($records['FDEC-EPIC-D003'].state_paths));epic_state_evidence=(Bind $epicPaths);migration_revisions=(Bind $migrationPaths);criteria_revisions=@($effective.revisions);matrix=$matrix}
    [IO.File]::WriteAllText("$task/evidence/fixture-readiness.json",(($ready | ConvertTo-Json -Depth 20)+"`n"),[Text.UTF8Encoding]::new($false))
    Write-ReadinessAcceptance $temp $taskRel 'evidence/fixture-readiness.json' 'synthetic-test'
    foreach ($action in 'claim','dispatch','resume','execute') {
        & "$temp/scripts/validate_tasks/admission.ps1" -Root $temp -TaskId 'FDEC-026' -ReadinessFile 'evidence/fixture-readiness.json' -Action $action
        Write-Output "PASS: actual $action admission for FDEC-026"
    }
    $rejected=$false
    try { & "$temp/scripts/validate_tasks/admission.ps1" -Root $temp -TaskId 'FDEC-026' -ReadinessFile 'evidence/fixture-readiness.json' -Action close }
    catch { if ($_.Exception.Message -like 'Dependency not Done:*') { $rejected=$true } else { throw } }
    if (!$rejected) { throw 'Actual close unexpectedly passed' }
    Write-Output 'PASS: actual close admission retains the dependency gate'
} finally {
    $resolved=[IO.Path]::GetFullPath($temp)
    $parent=[IO.Path]::GetFullPath([IO.Path]::GetTempPath())
    if (!$resolved.StartsWith($parent,[StringComparison]::OrdinalIgnoreCase) -or !(Split-Path $resolved -Leaf).StartsWith('fdec257-check-')) { throw 'Unsafe fixture cleanup target' }
    if (Test-Path -LiteralPath $resolved) { Remove-Item -LiteralPath $resolved -Recurse -Force }
}
