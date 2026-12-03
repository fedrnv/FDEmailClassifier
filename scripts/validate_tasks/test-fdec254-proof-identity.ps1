param([string]$Root = (Resolve-Path "$PSScriptRoot/../..").Path)
$ErrorActionPreference='Stop'
. "$Root/scripts/validate_tasks/identity.ps1"
$proof='Tasks/items/governance/FDEC-254-block-empty-runtime-inventory/evidence/closure-readiness-v1.json'
$event='Tasks/items/governance/FDEC-254-block-empty-runtime-inventory/events/20261202T232200000Z-codex-done.md'
$legacy='58bbccc44e7c1e0a8bc3e03f1ece79f2542543fd0c3ecae71f5fd4d8fd5ae30a'
if (!(Test-IdentityBinding $Root $proof $legacy)) { throw 'Original accepted proof rejected' }
$temp=Join-Path ([IO.Path]::GetTempPath()) ('fdec256-identity-'+[guid]::NewGuid().ToString('N'))
try {
    $clone=Join-Path $temp 'clone'
    git clone --quiet --shared --no-hardlinks -- "$Root" "$clone"
    if ($LASTEXITCODE -ne 0) { throw 'Cannot create clean fixture clone' }
    Copy-Item "$Root/scripts/validate_tasks/identity.ps1" "$clone/scripts/validate_tasks/identity.ps1" -Force
    . "$clone/scripts/validate_tasks/identity.ps1"
    $proofPath=Join-Path $clone $proof
    $eventPath=Join-Path $clone $event
    $bytes=[IO.File]::ReadAllBytes($proofPath)
    if ((Get-FileHash $proofPath -Algorithm SHA256).Hash.ToLowerInvariant() -eq $legacy) { throw 'Fixture did not exercise normalized checkout' }
    if (!(Test-IdentityBinding $clone $proof $legacy)) { throw 'Normalized accepted proof rejected' }
    [IO.File]::AppendAllText($proofPath,'tamper')
    if (Test-IdentityBinding $clone $proof $legacy) { throw 'Changed proof accepted' }
    [IO.File]::WriteAllBytes($proofPath,$bytes)
    if (Test-IdentityBinding $clone $proof ('0'*64)) { throw 'Wrong digest accepted' }
    $wrong='fixture-wrong-proof.json'
    Copy-Item $proofPath (Join-Path $clone $wrong)
    if (Test-IdentityBinding $clone $wrong $legacy) { throw 'Wrong path accepted' }
    $eventBytes=[IO.File]::ReadAllBytes($eventPath)
    [IO.File]::AppendAllText($eventPath,'tamper')
    if (Test-IdentityBinding $clone $proof $legacy) { throw 'Changed closure event accepted' }
    [IO.File]::WriteAllBytes($eventPath,$eventBytes)
    Move-Item -LiteralPath $eventPath -Destination ($eventPath+'.saved')
    if (Test-IdentityBinding $clone $proof $legacy) { throw 'Missing closure event accepted' }
    Move-Item -LiteralPath ($eventPath+'.saved') -Destination $eventPath
    $unpublished=Join-Path $temp 'unpublished'
    git init --quiet -- "$unpublished"
    if ($LASTEXITCODE -ne 0) { throw 'Cannot create unpublished fixture' }
    New-Item -ItemType Directory -Force (Split-Path (Join-Path $unpublished $proof)),(Split-Path (Join-Path $unpublished $event)) | Out-Null
    Copy-Item $proofPath (Join-Path $unpublished $proof)
    Copy-Item $eventPath (Join-Path $unpublished $event)
    if (Test-IdentityBinding $unpublished $proof $legacy) { throw 'Unpublished binding accepted' }
    $catalog=Get-Content "$clone/Tasks/policy/checkout-identities-076.json" -Raw | ConvertFrom-Json
    $verified=$false
    foreach ($row in $catalog.bindings) {
        $file=Join-Path $clone $row.path
        if ($row.legacy_sha256 -cne $row.canonical_sha256 -and (Test-Path -LiteralPath $file -PathType Leaf) -and (Get-IdentityHash $file) -ceq $row.canonical_sha256) {
            if (!(Test-IdentityBinding $clone $row.path $row.legacy_sha256)) { throw 'Existing legacy alias rejected' }
            $verified=$true;break
        }
    }
    if (!$verified) { throw 'No existing legacy alias fixture available' }
    Write-Output 'PASS: original and normalized proof; altered proof/event, wrong path/digest and unpublished binding rejected; prior alias preserved'
    & "$clone/scripts/validate_tasks/repository.ps1" -Root $clone
    Write-Output 'PASS: native repository validator on clean Git clone with candidate identity code'
} finally {
    $resolved=[IO.Path]::GetFullPath($temp);$parent=[IO.Path]::GetFullPath([IO.Path]::GetTempPath())
    if (!$resolved.StartsWith($parent,[StringComparison]::OrdinalIgnoreCase) -or !(Split-Path $resolved -Leaf).StartsWith('fdec256-identity-')) { throw 'Unsafe fixture cleanup target' }
    if (Test-Path -LiteralPath $resolved) { Remove-Item -LiteralPath $resolved -Recurse -Force }
}
