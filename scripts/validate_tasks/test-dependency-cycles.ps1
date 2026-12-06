$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/dependency-cycles.ps1"

$script:visits = @{}
function New-Node([string]$Id, [string[]]$Edges) {
    $script:visits[$Id] = 0
    $node = [PSCustomObject]@{ Id = $Id; Edges = @($Edges) }
    $node | Add-Member -MemberType ScriptProperty -Name dependencies -Value {
        $script:visits[$this.Id] = [int]$script:visits[$this.Id] + 1
        return $this.Edges
    }
    return $node
}

function Legacy-Check([hashtable]$Records) {
    function LegacyVisit($id, $stack) {
        if ($stack -contains $id) { throw "Dependency cycle: $id" }
        foreach ($dependency in $Records[$id].dependencies) { LegacyVisit $dependency (@($stack) + $id) }
    }
    foreach ($id in $Records.Keys) { LegacyVisit $id @() }
}

function Outcome([scriptblock]$Action) {
    try {
        $output = @(& $Action)
        if ($output.Count -ne 0) { throw 'Unexpected graph-check pipeline output' }
        return 'PASS'
    } catch {
        $message = $_.Exception.Message
        if ($message -notlike 'Dependency cycle: *') { throw }
        return $message
    }
}

function Assert-Parity([hashtable]$Graph, [string]$Name, [bool]$ExpectCycle) {
    $legacy = Outcome { Legacy-Check $Graph }
    $current = Outcome { Assert-DependencyGraphAcyclic $Graph }
    if ($legacy -cne $current -or (($current -ne 'PASS') -ne $ExpectCycle)) {
        throw "Graph result changed: $Name"
    }
}

# A layered diamond has exponentially many paths but only 37 distinct nodes.
# Script properties count actual dependency expansions, not elapsed time.
$diamond = @{}
$diamond['N0'] = New-Node 'N0' @()
for ($depth = 1; $depth -le 18; $depth++) {
    $edges = if ($depth -eq 1) { @('N0') } else { @("A$($depth-1)", "B$($depth-1)") }
    foreach ($prefix in @('A', 'B')) {
        $id = "$prefix$depth"
        $diamond[$id] = New-Node $id $edges
    }
}
if ((Outcome { Assert-DependencyGraphAcyclic $diamond }) -ne 'PASS') { throw 'Diamond rejected' }
if (@($script:visits.Values | Where-Object { $_ -ne 1 }).Count -ne 0 -or $script:visits.Count -ne 37) {
    throw 'A completed diamond node was expanded more than once'
}
Write-Output 'PASS: 37-node shared diamond expands each node once without pipeline output'

# Compare work on a smaller diamond against the original traversal directly.
$script:visits = @{}
$small = @{}
$small['N0'] = New-Node 'N0' @()
for ($depth = 1; $depth -le 8; $depth++) {
    $edges = if ($depth -eq 1) { @('N0') } else { @("A$($depth-1)", "B$($depth-1)") }
    foreach ($prefix in @('A', 'B')) {
        $id = "$prefix$depth"
        $small[$id] = New-Node $id $edges
    }
}
if ((Outcome { Legacy-Check $small }) -ne 'PASS') { throw 'Legacy diamond rejected' }
$legacyCount = ($script:visits.Values | Measure-Object -Sum).Sum
foreach ($id in @($script:visits.Keys)) { $script:visits[$id] = 0 }
if ((Outcome { Assert-DependencyGraphAcyclic $small }) -ne 'PASS') { throw 'Small diamond rejected' }
$currentCount = ($script:visits.Values | Measure-Object -Sum).Sum
if ($currentCount -ne 17 -or $legacyCount -le $currentCount) { throw 'Diamond traversal work did not decrease' }
Write-Output "PASS: 17-node diamond expansions $legacyCount -> $currentCount"

$cases = @(
    @{ name = 'self'; edges = @{ A = @('A') }; cycle = $true },
    @{ name = 'case-insensitive self'; edges = @{ A = @('a') }; cycle = $true },
    @{ name = 'disconnected cycle'; edges = @{ A = @(); B = @('C'); C = @('B') }; cycle = $true },
    @{ name = 'shared-edge cycle'; edges = @{ A = @('C'); B = @('C'); C = @('D'); D = @('A') }; cycle = $true },
    @{ name = 'repeated edges'; edges = @{ A = @('B','B'); B = @('C','C'); C = @() }; cycle = $false },
    @{ name = 'shared acyclic'; edges = @{ A = @('C'); B = @('C'); C = @('D'); D = @() }; cycle = $false }
)
foreach ($case in $cases) {
    $graph = @{}
    foreach ($id in $case.edges.Keys) { $graph[$id] = New-Node $id $case.edges[$id] }
    Assert-Parity $graph $case.name $case.cycle
}
Write-Output 'PASS: cycle and shared-edge outcomes match the original traversal'

# A completed-node cache must not survive the invocation that created it.
$mutable = @{}
$mutable['A'] = New-Node 'A' @('B')
$mutable['B'] = New-Node 'B' @()
if ((Outcome { Assert-DependencyGraphAcyclic $mutable }) -ne 'PASS') { throw 'Initial graph rejected' }
$mutable['B'].Edges = @('A')
if ((Outcome { Assert-DependencyGraphAcyclic $mutable }) -notlike 'Dependency cycle: *') {
    throw 'Changed graph reused a stale cache'
}
$mutable['B'].Edges = @()
if ((Outcome { Assert-DependencyGraphAcyclic $mutable }) -ne 'PASS') { throw 'Repaired graph rejected' }
Write-Output 'PASS: independent invocations observe graph mutations'

# Fixed-seed small graphs exercise disconnected, mixed-case and shared paths
# against the previous decision and error text without expensive fixtures.
$random = [Random]::new(296)
for ($iteration = 0; $iteration -lt 100; $iteration++) {
    $graph = @{}
    $ids = @('A','B','C','D','E','F')
    foreach ($id in $ids) {
        $edges = @()
        foreach ($target in $ids) { if ($random.Next(5) -eq 0) { $edges += $target } }
        $graph[$id] = New-Node $id $edges
    }
    $legacy = Outcome { Legacy-Check $graph }
    $current = Outcome { Assert-DependencyGraphAcyclic $graph }
    if ($legacy -cne $current) { throw "Fixed-seed graph mismatch: $iteration" }
}
Write-Output 'PASS: 100 fixed-seed graphs match the prior traversal'
