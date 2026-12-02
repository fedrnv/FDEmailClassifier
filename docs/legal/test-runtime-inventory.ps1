$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot/../..").Path
$temp = Join-Path ([IO.Path]::GetTempPath()) ('fdec-runtime-inventory-' + [guid]::NewGuid())
function MustReject([scriptblock]$Action, [string]$Expected) {
    try { & $Action } catch {
        if ($_.Exception.Message -match $Expected) { return }
        throw
    }
    throw "Expected rejection: $Expected"
}
try {
    New-Item -ItemType Directory "$temp/docs/legal" -Force | Out-Null
    foreach ($name in 'LICENSE','NOTICE','CONTRIBUTING.md','CODE_OF_CONDUCT.md','SECURITY.md') { Copy-Item "$root/$name" $temp }
    Copy-Item "$root/docs/legal/THIRD_PARTY.md" "$temp/docs/legal/THIRD_PARTY.md"
    $inventory = Get-Content "$root/docs/legal/inventory.json" -Raw | ConvertFrom-Json
    $inventory.materials = @($inventory.materials[0])
    $inventory | ConvertTo-Json -Depth 8 | Set-Content "$temp/docs/legal/inventory.json" -Encoding UTF8
    & "$PSScriptRoot/verify-governance.ps1" -Root $temp -ForDistribution
    Set-Content "$temp/Cargo.toml" '[package]' -Encoding UTF8
    $before = (Get-FileHash "$temp/docs/legal/inventory.json").Hash
    MustReject { & "$PSScriptRoot/verify-governance.ps1" -Root $temp -ForDistribution } 'Distribution blocked: Rust runtime dependency inventory is empty or missing'
    if ((Get-FileHash "$temp/docs/legal/inventory.json").Hash -ne $before) { throw 'Validator mutated input' }
    $inventory.PSObject.Properties.Remove('runtime_dependencies')
    $inventory | ConvertTo-Json -Depth 8 | Set-Content "$temp/docs/legal/inventory.json" -Encoding UTF8
    MustReject { & "$PSScriptRoot/verify-governance.ps1" -Root $temp -ForDistribution } 'Distribution blocked: Rust runtime dependency inventory is empty or missing'
    $inventory | Add-Member -NotePropertyName runtime_dependencies -NotePropertyValue @(@{ name = 'synthetic' })
    $inventory | ConvertTo-Json -Depth 8 | Set-Content "$temp/docs/legal/inventory.json" -Encoding UTF8
    MustReject { & "$PSScriptRoot/verify-governance.ps1" -Root $temp -ForDistribution } 'Runtime inventory requires locked graph'
    Write-Output 'PASS: historical no-Cargo baseline, empty/missing inventory, locked graph and input preservation'
} finally {
    $resolved = [IO.Path]::GetFullPath($temp)
    $parent = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
    if (!$resolved.StartsWith($parent, [StringComparison]::OrdinalIgnoreCase) -or !(Split-Path $resolved -Leaf).StartsWith('fdec-runtime-inventory-')) { throw 'Unsafe cleanup target' }
    if (Test-Path $resolved) { Remove-Item -LiteralPath $resolved -Recurse -Force }
}
