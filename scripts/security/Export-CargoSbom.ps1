# SPDX-License-Identifier: Apache-2.0
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$OutputPath
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath "$PSScriptRoot/../..").Path
$output = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputPath)
if (Test-Path -LiteralPath $output) { throw "SBOM output already exists: $output" }

$components = [Collections.Generic.List[object]]::new()
$dependencies = [Collections.Generic.List[object]]::new()
$rootReferences = [Collections.Generic.List[string]]::new()
$properties = [Collections.Generic.List[object]]::new()
$rootRef = 'fdec:locked-cargo-distribution-graphs'
$manifests = @('Cargo.toml', 'bindings/python/Cargo.toml', 'examples/http/Cargo.toml')
$registry = 'registry+https://github.com/rust-lang/crates.io-index'
$locks = [ordered]@{}
Push-Location -LiteralPath $root
try {
    foreach ($manifest in $manifests) {
        $lock = $manifest -replace '\.toml\z', '.lock'
        $locks[$lock] = (Get-FileHash -LiteralPath $lock -Algorithm SHA256).Hash.ToLowerInvariant()
    }
    foreach ($manifest in $manifests) {
        $lock = $manifest -replace '\.toml\z', '.lock'
        $properties.Add([ordered]@{ name = "fdec:lock-sha256:$lock"; value = $locks[$lock] })
        $json = & cargo +1.98.0 metadata --locked --offline --all-features --format-version 1 --manifest-path $manifest
        if ($LASTEXITCODE -ne 0) { throw "Locked Cargo metadata failed: $manifest" }
        $metadata = ($json -join "`n") | ConvertFrom-Json
        if (!$metadata.resolve.nodes -or !$metadata.workspace_members) { throw "Incomplete Cargo metadata: $manifest" }

        $refs = [Collections.Generic.Dictionary[string,string]]::new([StringComparer]::Ordinal)
        $byRef = [Collections.Generic.SortedDictionary[string,object]]::new([StringComparer]::Ordinal)
        foreach ($package in $metadata.packages) {
            $purl = "pkg:cargo/$($package.name)@$($package.version)"
            if ($package.source -ceq $registry) {
                $ref = "fdec:$manifest`:$purl"
            } elseif ($null -eq $package.source) {
                $prefix = $root.TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar
                $local = [IO.Path]::GetFullPath($package.manifest_path)
                if (!$local.StartsWith($prefix, [StringComparison]::Ordinal)) { throw "Path dependency outside repository: $local" }
                $relative = $local.Substring($prefix.Length).Replace('\', '/')
                $ref = "fdec:$manifest`:path:$relative"
            } else {
                throw "Unreviewed source for $($package.name): $($package.source)"
            }
            $component = [ordered]@{ type = 'library'; 'bom-ref' = $ref; name = $package.name; version = $package.version }
            if ($package.source) { $component.purl = $purl }
            if ($package.license) {
                # Cargo's legacy slash syntax represented an OR choice.
                $component.licenses = @(@{ expression = ($package.license -replace '/', ' OR ') })
            } elseif ($package.license_file) {
                $licenseFile = $package.license_file.Replace('\', '/')
                if ($licenseFile -match '^(?:/|[A-Za-z]:)|(?:^|/)\.\.(?:/|$)') {
                    throw "Unreviewed license file path for $($package.name) $($package.version)"
                }
                $component.properties = @(@{ name = 'fdec:cargo-license-file'; value = $licenseFile })
            } else {
                throw "Missing declared license for $($package.name) $($package.version)"
            }
            $refs.Add($package.id, $ref)
            $byRef.Add($ref, $component)
        }
        foreach ($component in $byRef.Values) { $components.Add($component) }
        foreach ($id in $metadata.workspace_members) { $rootReferences.Add($refs[$id]) }
        $edges = [Collections.Generic.SortedDictionary[string,object]]::new([StringComparer]::Ordinal)
        foreach ($node in $metadata.resolve.nodes) {
            $ref = $refs[$node.id]
            $targets = [string[]]@($node.dependencies | ForEach-Object { $refs[$_] })
            [Array]::Sort($targets, [StringComparer]::Ordinal)
            $edges.Add($ref, [ordered]@{ ref = $ref; dependsOn = $targets })
        }
        foreach ($edge in $edges.Values) { $dependencies.Add($edge) }
    }
    foreach ($lock in $locks.Keys) {
        if ((Get-FileHash -LiteralPath $lock -Algorithm SHA256).Hash.ToLowerInvariant() -cne $locks[$lock]) {
            throw "Cargo lockfile changed while generating SBOM: $lock"
        }
    }
    $rootReferences.Sort([StringComparer]::Ordinal)
    $dependencies.Insert(0, [ordered]@{ ref = $rootRef; dependsOn = $rootReferences.ToArray() })
    $bom = [ordered]@{
        '$schema' = 'http://cyclonedx.org/schema/bom-1.6.schema.json'
        bomFormat = 'CycloneDX'; specVersion = '1.6'; version = 1
        metadata = [ordered]@{
            component = [ordered]@{ type = 'application'; name = 'FDEmailClassifier locked Cargo distribution graphs'; 'bom-ref' = $rootRef }
            properties = $properties.ToArray()
        }
        components = $components.ToArray()
        dependencies = $dependencies.ToArray()
    }
    $text = (($bom | ConvertTo-Json -Depth 15) -replace "`r`n", "`n") + "`n"
    $bytes = [Text.UTF8Encoding]::new($false).GetBytes($text)
    # Write a complete file before the same-directory, non-overwriting move.
    $temporary = Join-Path ([IO.Path]::GetDirectoryName($output)) ('.fdec-sbom-' + [guid]::NewGuid())
    $stream = [IO.File]::Open($temporary, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    try {
        try { $stream.Write($bytes, 0, $bytes.Length) } finally { $stream.Dispose() }
        [IO.File]::Move($temporary, $output)
    } finally { [IO.File]::Delete($temporary) }
} finally { Pop-Location }
