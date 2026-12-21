# SPDX-License-Identifier: Apache-2.0
param([Parameter(Mandatory)][string]$Scratch)

$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/Get-ReleaseInputs.ps1"

function Assert-Rejected([scriptblock]$Action, [string]$Expected) {
    try { & $Action } catch {
        if ($_.Exception.Message -like "*$Expected*") { return }
        throw
    }
    throw "Expected rejection: $Expected"
}

function New-FixtureZip([string]$Path, [string[]]$Names, [int]$Attributes = 0, [int]$KeyBytes = 32) {
    $file = [IO.File]::Open($Path, [IO.FileMode]::CreateNew)
    try {
        $zip = [IO.Compression.ZipArchive]::new($file, [IO.Compression.ZipArchiveMode]::Create)
        try {
            foreach ($name in $Names) {
                $entry = $zip.CreateEntry($name)
                $entry.ExternalAttributes = $Attributes
                $stream = $entry.Open()
                try {
                    $length = if ($name -ceq 'public-key.bin') { $KeyBytes } else { 1 }
                    $bytes = [byte[]]::new($length)
                    $stream.Write($bytes, 0, $bytes.Length)
                } finally { $stream.Dispose() }
            }
        } finally { $zip.Dispose() }
    } finally { $file.Dispose() }
    (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

$origin = 'https://inputs.example.test'
$url = "$origin/releases/exact.zip"
Assert-ReleaseInputUrl $origin $url
foreach ($bad in @(
    "$origin.evil.test/releases/exact.zip",
    "$origin/@evil.test/exact.zip",
    "$origin/releases/../exact.zip",
    "$origin/releases/x.zip?signature=value",
    'http://inputs.example.test/exact.zip',
    'https://inputs.example.test:443/exact.zip'
)) { Assert-Rejected { Assert-ReleaseInputUrl $origin $bad } 'approved HTTPS origin' }

# Intercept transport locally. Every rejection has to occur before staging.
if (Test-Path Alias:curl) { Remove-Item Alias:curl }
function curl {
    $script:curlArgs = $args
    $global:LASTEXITCODE = $script:curlExit
    $script:curlStatus
}
$curlStatus = '200'
$curlExit = 0
Save-ReleaseInputs $origin $url 'unused.zip'
if ($curlArgs[0] -cne '--disable' -or '--location' -cin $curlArgs -or
    ($curlArgs -join ' ') -cnotlike '*--proto =https*' -or $curlArgs[-1] -cne $url) {
    throw 'The curl transport flags differ from the approved route.'
}
$curlStatus = '302'
Assert-Rejected { Save-ReleaseInputs $origin $url 'unused.zip' } 'Could not download'
$curlStatus = '200'
$curlExit = 63
Assert-Rejected { Save-ReleaseInputs $origin $url 'unused.zip' } 'Could not download'

$temp = (Resolve-Path -LiteralPath $Scratch).Path
$root = (New-Item -ItemType Directory -Path (Join-Path $temp ('fdec-input-test-' + [guid]::NewGuid()))).FullName
try {
    $artifact = 'sdk.tar.gz'
    $names = @("inbox/$artifact", 'fdupdate-publish.py', 'fdec-release-manifest', 'public-key.bin',
        'artifact-manifest.json', 'artifact-manifest.sig')
    $archive = Join-Path $root 'input.zip'
    $destination = Join-Path $root 'extracted'
    $sha = New-FixtureZip $archive $names
    Assert-Rejected { Expand-ReleaseInputs $archive ('0' * 64) $destination $artifact } 'protected approval'
    if (Test-Path -LiteralPath $destination) { throw 'A rejected digest was unpacked.' }
    Expand-ReleaseInputs $archive $sha $destination $artifact
    if (@(Get-ChildItem -LiteralPath $destination -Recurse -File).Count -ne $names.Count -or
        !(Test-Path -LiteralPath (Join-Path $destination "inbox/$artifact") -PathType Leaf)) {
        throw 'The exact input bundle did not unpack.'
    }

    $invalidEntries = @(
        @{File = 'traversal'; Names = @('../sdk.tar.gz') + $names[1..5]},
        @{File = 'duplicate'; Names = @($names[1]) + $names[1..5]},
        @{File = 'missing'; Names = $names[0..4]},
        @{File = 'link'; Names = $names; Attributes = -1610612736},
        @{File = 'large'; Names = $names; KeyBytes = 33}
    )
    foreach ($case in $invalidEntries) {
        $archive = Join-Path $root ($case.File + '.zip')
        $destination = Join-Path $root $case.File
        $options = @{}
        if ($case.ContainsKey('Attributes')) { $options.Attributes = $case.Attributes }
        if ($case.ContainsKey('KeyBytes')) { $options.KeyBytes = $case.KeyBytes }
        $sha = New-FixtureZip $archive $case.Names @options
        Assert-Rejected { Expand-ReleaseInputs $archive $sha $destination $artifact } 'Unexpected release input'
        if (Test-Path -LiteralPath $destination) { throw 'A rejected inventory was unpacked.' }
    }
} finally {
    if ((Split-Path -Parent $root).TrimEnd('\', '/') -cne $temp.TrimEnd('\', '/')) { throw 'Unexpected scratch parent.' }
    Remove-Item -LiteralPath $root -Recurse -Force
}
Write-Output 'PASS: hosted release inputs and negative boundaries'
