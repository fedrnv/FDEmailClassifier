# Copyright 2026 FDEmailClassifier contributors
# SPDX-License-Identifier: Apache-2.0
param([switch]$ManagedFixtures)

$ErrorActionPreference = 'Stop'
$powershell = Join-Path $PSHOME 'powershell.exe'
$runner = Join-Path $PSScriptRoot 'Invoke-LocalVerification.ps1'
$names = @('CARGO_TARGET_DIR', 'TEMP', 'TMP')

function Assert-Equal($Actual, $Expected, [string]$Context) {
    if ($Actual -cne $Expected) {
        throw "${Context}: expected '$Expected', got '$Actual'"
    }
}

function Assert-Rejected([scriptblock]$Action, [string]$Expected) {
    try { & $Action } catch {
        if ($_.Exception.Message -like "*$Expected*") { return }
        throw
    }
    throw "Expected rejection containing '$Expected'"
}

function Encode-Command([string]$Command) {
    [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($Command))
}

if (!$ManagedFixtures) {
    $prior = @{}
    foreach ($name in $names) { $prior[$name] = [Environment]::GetEnvironmentVariable($name, 'Process') }
    $outerLocation = (Get-Location).Path
    $output = @(& $runner -Program $powershell -ArgumentList @('-NoProfile', '-File', $PSCommandPath, '-ManagedFixtures'))
    Assert-Equal $LASTEXITCODE 0 'Fixture lifetime exit code'
    foreach ($name in $names) {
        Assert-Equal ([Environment]::GetEnvironmentVariable($name, 'Process')) $prior[$name] "Restored $name"
    }
    Assert-Equal (Get-Location).Path $outerLocation 'Caller location'
    $outer = @($output | Where-Object { $_ -like 'fixture-root=*' })
    Assert-Equal $outer.Count 1 'Reported outer scratch path'
    Assert-Equal (Test-Path -LiteralPath ($outer[0].Substring('fixture-root='.Length))) $false 'Outer scratch cleanup'
    Assert-Equal @($output | Where-Object { $_ -eq 'unexpected launch' }).Count 0 'Rejected children never started'
    $output | Where-Object { $_ -notlike 'fixture-root=*' }
    return
}

$outerScratch = Split-Path -Parent $env:TEMP
$checkout = Split-Path -Parent $PSScriptRoot
$expected = [IO.Path]::Combine($checkout, 'local')
if ((Split-Path -Parent $outerScratch) -ne $expected -or
    (Split-Path -Leaf $outerScratch) -cnotmatch '^verification-[a-f0-9]{32}$' -or
    (Split-Path -Leaf $env:TEMP) -ne 'temp' -or $env:TEMP -ne $env:TMP) {
    throw 'The test fixture child requires runner-owned temporary space.'
}
Write-Output "fixture-root=$outerScratch"

$fixture = Join-Path $env:TEMP 'f x'
$fixtureScripts = Join-Path $fixture 'scripts'
$null = [IO.Directory]::CreateDirectory($fixtureScripts)
git -C $fixture init --quiet
Assert-Equal $LASTEXITCODE 0 'Initialize offline fixture'
Copy-Item -LiteralPath $runner -Destination $fixtureScripts
$fixtureRunner = Join-Path $fixtureScripts 'Invoke-LocalVerification.ps1'
$local = Join-Path $fixture 'local'
$noLaunch = Encode-Command 'Write-Output "unexpected launch"'
$ordinaryChild = @('-NoProfile', '-EncodedCommand', $noLaunch)

Assert-Rejected { & $fixtureRunner -Program $powershell -ArgumentList $ordinaryChild } 'must ignore'
Assert-Equal (Test-Path -LiteralPath $local) $false 'Unignored local path'
$exclude = Join-Path $fixture '.git/info/exclude'
[IO.File]::AppendAllText($exclude, "/local/verification-*/`n")
Assert-Rejected { & $fixtureRunner -Program $powershell -ArgumentList $ordinaryChild } 'local/ directory itself'
Assert-Equal (Test-Path -LiteralPath $local) $false 'Leaf-only ignore leaves local path absent'
[IO.File]::AppendAllText($exclude, "/local/`n!/local/`n")
Assert-Rejected { & $fixtureRunner -Program $powershell -ArgumentList $ordinaryChild } 'local/ directory itself'
Assert-Equal (Test-Path -LiteralPath $local) $false 'Negation leaves local path absent'
[IO.File]::AppendAllText($exclude, "/local/`n")

$neighbor = Join-Path $env:TEMP 'adjacent fixture'
$null = [IO.Directory]::CreateDirectory($neighbor)
$sentinel = Join-Path $neighbor 'sentinel'
[IO.File]::WriteAllText($sentinel, 'preserve this content')
$null = New-Item -ItemType Junction -Path $local -Target $neighbor
try {
    Assert-Rejected { & $fixtureRunner -Program $powershell -ArgumentList $ordinaryChild } 'ordinary directory'
    Assert-Equal @(Get-ChildItem -LiteralPath $neighbor -Force).Count 1 'Redirected parent contents'
} finally {
    [IO.Directory]::Delete($local, $false)
}

$null = [IO.Directory]::CreateDirectory($local)
$insideNeighbor = Join-Path $local 'adjacent fixture'
$null = [IO.Directory]::CreateDirectory($insideNeighbor)
[IO.File]::Copy($sentinel, (Join-Path $insideNeighbor 'sentinel'))
$original = @{}
foreach ($name in $names) { $original[$name] = [Environment]::GetEnvironmentVariable($name, 'Process') }
$paths = @()
foreach ($code in @(0, 29)) {
    $child = @'
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$scratch = Split-Path -Parent $env:TEMP
if ($env:TEMP -ne $env:TMP -or $env:CARGO_TARGET_DIR -ne (Join-Path $scratch 'target')) { exit 91 }
$nested = Join-Path $env:TEMP 'g'
$null = [IO.Directory]::CreateDirectory($nested)
git -C $nested init --quiet
if ($LASTEXITCODE -ne 0) { exit 92 }
$object = 'synthetic object' | git -C $nested hash-object -w --stdin
if ($LASTEXITCODE -ne 0) { exit 93 }
$blob = Join-Path $nested ".git/objects/$($object.Substring(0, 2))/$($object.Substring(2))"
$file = Get-Item -LiteralPath $blob -Force
$file.IsReadOnly = $true
[IO.File]::WriteAllText((Join-Path $env:CARGO_TARGET_DIR 'synthetic target'), 'build output')
Write-Output "scratch=$scratch"
Write-Output 'child output with spaces'
exit EXIT_CODE
'@
    $child = Encode-Command ($child.Replace('EXIT_CODE', [string]$code))
    $output = @(& $fixtureRunner -Program $powershell -ArgumentList @('-NoProfile', '-EncodedCommand', $child))
    Assert-Equal $LASTEXITCODE $code 'Child exit code'
    foreach ($name in $names) {
        Assert-Equal ([Environment]::GetEnvironmentVariable($name, 'Process')) $original[$name] "Restored $name after exit $code"
    }
    Assert-Equal $output[1] 'child output with spaces' 'Child output'
    $scratch = $output[0].Substring('scratch='.Length)
    Assert-Equal (Split-Path -Parent $scratch) $local 'Child scratch parent'
    Assert-Equal (Test-Path -LiteralPath $scratch) $false 'Child scratch cleanup'
    $paths += $scratch
}
Assert-Equal @($paths | Select-Object -Unique).Count 2 'Unique owned scratch paths'
Assert-Equal @(Get-ChildItem -LiteralPath $local -Force).Count 1 'Adjacent local fixture'

$selfCleanChild = Encode-Command @'
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$scratch = Split-Path -Parent $env:TEMP
[IO.Directory]::Delete($env:TEMP, $false)
[IO.Directory]::Delete($env:CARGO_TARGET_DIR, $false)
[IO.File]::Delete((Join-Path $scratch '.owner'))
[IO.Directory]::Delete($scratch, $false)
exit 37
'@
& $fixtureRunner -Program $powershell -ArgumentList @('-NoProfile', '-EncodedCommand', $selfCleanChild)
Assert-Equal $LASTEXITCODE 37 'Exit code after child removes the scratch directory'

$redirectChild = Encode-Command @'
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$target = Join-Path (Split-Path -Parent (Split-Path -Parent $env:TEMP)) 'adjacent fixture'
$link = Join-Path $env:TEMP 'junction'
$null = New-Item -ItemType Junction -Path $link -Target $target
'@
try {
    Assert-Rejected {
        & $fixtureRunner -Program $powershell -ArgumentList @('-NoProfile', '-EncodedCommand', $redirectChild)
    } 'Refusing to traverse a reparse point'
    Assert-Equal ([IO.File]::ReadAllText((Join-Path $insideNeighbor 'sentinel'))) 'preserve this content' 'Nested link target'
} finally {
    # Unlink only the test-created junction in this isolated fixture. The
    # enclosing verification lifetime will clean up its remaining files.
    foreach ($owned in Get-ChildItem -LiteralPath $local -Directory -Filter 'verification-*') {
        $link = Join-Path $owned.FullName 'temp/junction'
        $item = Get-Item -LiteralPath $link -Force -ErrorAction SilentlyContinue
        if ($item -and ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            [IO.Directory]::Delete($link, $false)
        }
    }
}
Assert-Rejected {
    $replaceChild = Encode-Command @'
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$scratch = Split-Path -Parent $env:TEMP
$local = Split-Path -Parent $scratch
Move-Item -LiteralPath $scratch -Destination (Join-Path $local 'moved')
Move-Item -LiteralPath (Join-Path $local 'adjacent fixture') -Destination $scratch
'@
    & $fixtureRunner -Program $powershell -ArgumentList @('-NoProfile', '-EncodedCommand', $replaceChild)
} 'scratch ownership changed'
$replacement = @(Get-ChildItem -LiteralPath $local -Directory -Filter 'verification-*' |
    Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'sentinel') })
Assert-Equal $replacement.Count 1 'Replacement scratch containing adjacent fixture'
Assert-Equal ([IO.File]::ReadAllText((Join-Path $replacement[0].FullName 'sentinel'))) 'preserve this content' 'Replacement path sentinel'

$danglingChild = Encode-Command @'
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$scratch = Split-Path -Parent $env:TEMP
$local = Split-Path -Parent $scratch
Move-Item -LiteralPath $scratch -Destination (Join-Path $local 'moved-again')
$target = Join-Path $local 'temporary junction target'
$null = [IO.Directory]::CreateDirectory($target)
$null = New-Item -ItemType Junction -Path $scratch -Target $target
[IO.Directory]::Delete($target, $false)
'@
try {
    Assert-Rejected {
        & $fixtureRunner -Program $powershell -ArgumentList @('-NoProfile', '-EncodedCommand', $danglingChild)
    } 'Expected the owned scratch directory'
} finally {
    foreach ($entry in Get-ChildItem -LiteralPath $local -Directory -Filter 'verification-*') {
        if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            [IO.Directory]::Delete($entry.FullName, $false)
        }
    }
}
Assert-Equal ([IO.File]::ReadAllText($sentinel)) 'preserve this content' 'Parent link target'
Write-Output 'PASS: verification lifetime, child exit and output, environment restoration, and scratch ownership.'
