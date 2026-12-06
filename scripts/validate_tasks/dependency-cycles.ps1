# Validate a static dependency graph without re-walking completed subgraphs.
function Assert-DependencyGraphAcyclic([hashtable]$Records) {
    # This cache belongs to one invocation. A node is complete only after all
    # its descendants have passed; in-progress nodes remain visible in stack.
    $completed = @{}
    function Visit($id, $stack) {
        if ($stack -contains $id) { throw "Dependency cycle: $id" }
        if ($completed.ContainsKey($id)) { return }
        foreach ($dependency in $Records[$id].dependencies) { Visit $dependency (@($stack) + $id) }
        $completed[$id] = $true
    }
    foreach ($id in $Records.Keys) { Visit $id @() }
}
