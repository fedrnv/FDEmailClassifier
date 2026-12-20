# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
param(
    [Parameter(Mandatory)][string]$Program,
    [string[]]$ArgumentList = @()
)

$ErrorActionPreference = 'Stop'

function Assert-PlainDirectoryChain([IO.DirectoryInfo]$Directory) {
    if ($Directory.Parent) { Assert-PlainDirectoryChain $Directory.Parent }
    $Directory.Refresh()
    if (!$Directory.Exists -or ($Directory.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw "Expected an ordinary directory in the verification path: $($Directory.FullName)"
    }
}

function Get-OptionalEntry([string]$Path) {
    try { Get-Item -LiteralPath $Path -Force } catch [System.Management.Automation.ItemNotFoundException] {}
}

function Remove-OwnedEntry([IO.FileSystemInfo]$Entry) {
    $Entry.Refresh()
    if ($Entry.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw "Refusing to traverse a reparse point: $($Entry.FullName)"
    }

    if ($Entry -is [IO.DirectoryInfo]) {
        foreach ($child in $Entry.EnumerateFileSystemInfos()) {
            Remove-OwnedEntry $child
        }
        $Entry.Delete($false)
        return
    }

    if ($Entry.IsReadOnly) {
        $file = Get-Item -LiteralPath $Entry.FullName -Force
        if ($file.LinkType -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Refusing to change attributes on a linked file: $($Entry.FullName)"
        }
        $Entry.IsReadOnly = $false
    }
    $Entry.Delete()
}

$checkout = [IO.DirectoryInfo]::new((Split-Path -Parent $PSScriptRoot))
Assert-PlainDirectoryChain ([IO.DirectoryInfo]::new($PSScriptRoot))
$top = git -C $checkout.FullName rev-parse --show-toplevel
if ($LASTEXITCODE -ne 0 -or [IO.Path]::GetFullPath($top) -ne $checkout.FullName) {
    throw 'The verification runner must be in the scripts directory of its Git checkout.'
}

$command = Get-Command -Name $Program -CommandType Application
$leaf = "verification-$([Guid]::NewGuid().ToString('N'))"
$localPath = Join-Path $checkout.FullName 'local'
$local = [IO.DirectoryInfo]::new($localPath)
$existingLocal = Get-OptionalEntry $localPath
if ($existingLocal) { Assert-PlainDirectoryChain $local }

git -C $checkout.FullName check-ignore -q -- 'local/'
if ($LASTEXITCODE -ne 0) {
    throw 'The checkout must ignore the local/ directory itself.'
}
git -C $checkout.FullName check-ignore -q -- "local/$leaf/"
if ($LASTEXITCODE -ne 0) {
    throw 'The checkout must ignore the verification scratch path under local/.'
}

if (!$existingLocal) { $null = [IO.Directory]::CreateDirectory($localPath) }
Assert-PlainDirectoryChain $local

$scratchPath = Join-Path $local.FullName $leaf
$ownerPath = Join-Path $scratchPath '.owner'
$ownerToken = [Guid]::NewGuid().ToString('N')
$redirected = @{
    CARGO_TARGET_DIR = Join-Path $scratchPath 'target'
    TEMP = Join-Path $scratchPath 'temp'
    TMP = Join-Path $scratchPath 'temp'
}
$original = @{}
foreach ($name in $redirected.Keys) {
    $original[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
}

# New-Item without -Force fails if the generated path already exists.
$null = New-Item -ItemType Directory -Path $scratchPath
$exitCode = $null
$ownerSet = $false
try {
    [IO.File]::WriteAllText($ownerPath, $ownerToken)
    $ownerSet = $true
    $null = [IO.Directory]::CreateDirectory($redirected.CARGO_TARGET_DIR)
    $null = [IO.Directory]::CreateDirectory($redirected.TEMP)
    foreach ($name in $redirected.Keys) {
        [Environment]::SetEnvironmentVariable($name, $redirected[$name], 'Process')
    }

    # Let diagnostics from a failing native child flow to the caller.
    $PSNativeCommandUseErrorActionPreference = $false
    $ErrorActionPreference = 'Continue'
    $global:LASTEXITCODE = $null
    & $command.Source @ArgumentList
    $exitCode = $global:LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    if ($null -eq $exitCode) { throw "Verification child did not report an exit code: $Program" }
} finally {
    $ErrorActionPreference = 'Stop'
    foreach ($name in $original.Keys) {
        [Environment]::SetEnvironmentVariable($name, $original[$name], 'Process')
    }
    try {
        $scratch = [IO.DirectoryInfo]::new($scratchPath)
        if ($scratch.Parent.FullName -ne $local.FullName -or $scratch.Name -cne $leaf) {
            throw "Unexpected owned scratch location: $scratchPath"
        }
        Assert-PlainDirectoryChain $local
        $entry = Get-OptionalEntry $scratchPath
        if ($entry) {
            if ($entry -isnot [IO.DirectoryInfo] -or ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw "Expected the owned scratch directory at: $scratchPath"
            }
            if ($ownerSet) {
                $owner = Get-OptionalEntry $ownerPath
                if ($owner -isnot [IO.FileInfo] -or ($owner.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
                    [IO.File]::ReadAllText($ownerPath) -cne $ownerToken) {
                    throw "Verification scratch ownership changed: $scratchPath"
                }
            }
            Remove-OwnedEntry $entry
        }
    } catch {
        $childResult = if ($null -eq $exitCode) { 'unknown' } else { $exitCode }
        throw "Local verification scratch cleanup failed at '$scratchPath' (child exit $childResult). $_"
    }
}
exit $exitCode
