$ErrorActionPreference = 'Stop'

# These are exactly the disposable outputs created by FDEC-282. No shared
# Cargo target, previous task workspace, source checkout or model is removed.
$auditRoot = Join-Path $env:LOCALAPPDATA 'FDEmailClassifier\audit-tools'
$workspaceRoot = (Resolve-Path -LiteralPath (Get-Location).Path).Path
$expectedWorkspace = 'C:\GitHub\FDEmailClassifier'
$expectedAuditRoot = 'C:\Users\Administrator\AppData\Local\FDEmailClassifier\audit-tools'
if (-not [string]::Equals($workspaceRoot, $expectedWorkspace, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Unexpected workspace'
}
if (-not [string]::Equals([IO.Path]::GetFullPath($auditRoot), $expectedAuditRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Unexpected audit root'
}
function Assert-NoReparseChain([string] $Path) {
    $absolute = [IO.Path]::GetFullPath($Path)
    $drive = [IO.Path]::GetPathRoot($absolute)
    if (-not [string]::Equals($drive, 'C:\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Unexpected drive' }
    $current = $drive
    $rootItem = Get-Item -LiteralPath $current -Force -ErrorAction Stop
    if (($rootItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Drive is a reparse point' }
    foreach ($part in $absolute.Substring($drive.Length).Split([char]'\', [StringSplitOptions]::RemoveEmptyEntries)) {
        $current = Join-Path $current $part
        $item = Get-Item -LiteralPath $current -Force -ErrorAction Stop
        if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Path contains a reparse point' }
    }
}
function Assert-NoReparseTree([string] $Path) {
    $pending = [Collections.Generic.Stack[string]]::new()
    $pending.Push($Path)
    while ($pending.Count -gt 0) {
        $directory = $pending.Pop()
        Assert-NoReparseChain $directory
        foreach ($child in @(Get-ChildItem -LiteralPath $directory -Force -ErrorAction Stop)) {
            if (($child.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Task target contains a reparse point' }
            if ($child.PSIsContainer) { $pending.Push($child.FullName) }
        }
    }
}
function Assert-NoTargetWriters {
    # CARGO_TARGET_DIR can be inherited without appearing in a command line.
    # Refuse cleanup while any known build worker is active, even if unrelated.
    $names = @('cargo.exe', 'rustc.exe', 'rust-lld.exe', 'cmake.exe', 'MSBuild.exe',
               'cl.exe', 'link.exe', 'lld-link.exe', 'lib.exe', 'rc.exe',
               'cvtres.exe', 'ninja.exe', 'nmake.exe', 'maturin.exe', 'build-script-build.exe',
               'clang.exe', 'clang++.exe', 'gcc.exe', 'g++.exe', 'cc1plus.exe', 'sccache.exe', 'ccache.exe')
    $builders = @(Get-CimInstance Win32_Process -ErrorAction Stop | Where-Object {
        $_.Name -in $names -or $_.Name -match '^build[-_]script[-_]build(-[0-9a-f]+)?\.exe$'
    })
    if ($builders.Count -ne 0) { throw 'A build worker is active' }
}
Assert-NoReparseChain $workspaceRoot
Assert-NoReparseChain $auditRoot
$targets = @(
    @{ Parent = $auditRoot; Name = 'fdec282-win-target' },
    @{ Parent = (Join-Path $workspaceRoot 'target'); Name = 'fdec282-win-v2' }
)
$checkedTargets = @()
foreach ($entry in $targets) {
    $parent = (Resolve-Path -LiteralPath $entry.Parent).Path
    $expected = Join-Path $parent $entry.Name
    if (-not (Test-Path -LiteralPath $expected -PathType Container)) { throw 'Task target unavailable' }
    Assert-NoReparseChain $expected
    $resolved = (Resolve-Path -LiteralPath $expected).Path
    if (-not [string]::Equals($resolved, $expected, [StringComparison]::OrdinalIgnoreCase)) { throw 'Task target resolution changed' }
    $rootItem = Get-Item -LiteralPath $resolved -Force
    if (($rootItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Task target is a reparse point' }
    Assert-NoReparseTree $resolved
    $checkedTargets += $resolved
}
$files = @(
    @{ Name = 'fdec282-base-518978c.tar'; Sha = '46d7adbb48da8e3369cbe40416c2dc6e87bde3b5751d37d6cf2c8728474338c2' },
    @{ Name = 'fdec282-random-noncausal.gguf'; Sha = '7b22fae0c04211255b8d7db3fcc7665eafd0bebf1e275a04263f358ab13abe3f' }
)
$checkedFiles = @()
$audit = (Resolve-Path -LiteralPath $auditRoot).Path
foreach ($entry in $files) {
    $expected = Join-Path $audit $entry.Name
    Assert-NoReparseChain $expected
    $resolved = (Resolve-Path -LiteralPath $expected).Path
    if (-not [string]::Equals($resolved, $expected, [StringComparison]::OrdinalIgnoreCase)) { throw 'Task file resolution changed' }
    $item = Get-Item -LiteralPath $resolved -Force
    if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Invalid task file' }
    if ((Get-FileHash -LiteralPath $resolved -Algorithm SHA256).Hash -ine $entry.Sha) { throw 'Task file hash changed' }
    $checkedFiles += @{ Path = $resolved; Sha = $entry.Sha }
}
$before = (Get-PSDrive C).Free
Assert-NoTargetWriters
foreach ($path in $checkedTargets) {
    Assert-NoReparseChain $path
    $resolved = (Resolve-Path -LiteralPath $path).Path
    if (-not [string]::Equals($resolved, $path, [StringComparison]::OrdinalIgnoreCase)) { throw 'Task target resolution changed' }
    Assert-NoReparseTree $path
    Assert-NoTargetWriters
    Remove-Item -LiteralPath $path -Recurse -Force -ErrorAction Stop
}
foreach ($entry in $checkedFiles) {
    $path = $entry.Path
    Assert-NoReparseChain $path
    $resolved = (Resolve-Path -LiteralPath $path).Path
    if (-not [string]::Equals($resolved, $path, [StringComparison]::OrdinalIgnoreCase)) { throw 'Task file resolution changed' }
    $item = Get-Item -LiteralPath $path -Force
    if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Invalid task file' }
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ine $entry.Sha) { throw 'Task file hash changed' }
    Remove-Item -LiteralPath $path -Force -ErrorAction Stop
}
$after = (Get-PSDrive C).Free
Write-Output "Removed two FDEC-282 build directories and two verified disposable files. Observed C: free-space change: $($after - $before) bytes."
