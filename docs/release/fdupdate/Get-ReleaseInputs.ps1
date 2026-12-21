# SPDX-License-Identifier: Apache-2.0
Add-Type -AssemblyName System.IO.Compression

function Assert-ReleaseInputUrl([string]$Origin, [string]$Url) {
    if ($Origin -cnotmatch '\Ahttps://[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\.[a-z]{2,}\z' -or
        !$Url.StartsWith($Origin + '/', [StringComparison]::Ordinal) -or
        $Url.Substring($Origin.Length) -cnotmatch '\A(?:/[A-Za-z0-9][A-Za-z0-9._-]*)+\.zip\z') {
        throw 'An exact ZIP URL on the approved HTTPS origin is required.'
    }
}

function Save-ReleaseInputs([string]$Origin, [string]$Url, [string]$Archive) {
    Assert-ReleaseInputUrl $Origin $Url
    $status = & curl --disable --silent --fail --proto '=https' --max-redirs 0 `
        --connect-timeout 20 --max-time 600 --max-filesize 608174080 `
        --output $Archive --write-out '%{http_code}' -- $Url
    if ($LASTEXITCODE -ne 0 -or $status -cne '200') {
        throw 'Could not download the release inputs from the approved HTTPS URL.'
    }
}

function Expand-ReleaseInputs([string]$Archive, [string]$Digest, [string]$Destination, [string]$Artifact) {
    if ($Artifact -cnotmatch '\A[A-Za-z0-9][A-Za-z0-9._-]{0,127}\z' -or
        $Digest -cnotmatch '\A[0-9a-f]{64}\z') {
        throw 'The approved artifact filename and bundle digest are required.'
    }
    $file = Get-Item -LiteralPath $Archive -Force
    if ($file -isnot [IO.FileInfo] -or $file.Attributes.HasFlag([IO.FileAttributes]::ReparsePoint) -or
        $file.Length -eq 0 -or $file.Length -gt 608174080 -or
        (Get-FileHash -LiteralPath $Archive -Algorithm SHA256).Hash.ToLowerInvariant() -cne $Digest) {
        throw 'The release input bundle does not match protected approval.'
    }

    $limits = [Collections.Generic.Dictionary[string,long]]::new([StringComparer]::Ordinal)
    $limits.Add("inbox/$Artifact", 536870912)
    $limits.Add('fdupdate-publish.py', 65536)
    $limits.Add('fdec-release-manifest', 67108864)
    $limits.Add('public-key.bin', 32)
    $limits.Add('artifact-manifest.json', 1048576)
    $limits.Add('artifact-manifest.sig', 64)

    $stream = [IO.File]::OpenRead($Archive)
    try {
        $zip = [IO.Compression.ZipArchive]::new($stream, [IO.Compression.ZipArchiveMode]::Read)
        try {
            $seen = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)
            if ($zip.Entries.Count -ne $limits.Count) { throw 'Unexpected release input inventory.' }
            foreach ($entry in $zip.Entries) {
                $name = $entry.FullName
                $unixType = ($entry.ExternalAttributes -shr 16) -band 0xf000
                if (!$limits.ContainsKey($name) -or !$seen.Add($name) -or $entry.Length -le 0 -or
                    $entry.Length -gt $limits[$name] -or $unixType -notin @(0, 0x8000) -or
                    ($entry.ExternalAttributes -band 0x410)) {
                    throw 'Unexpected release input ZIP entry.'
                }
            }

            New-Item -ItemType Directory -Path $Destination | Out-Null
            New-Item -ItemType Directory -Path (Join-Path $Destination 'inbox') | Out-Null
            $buffer = [byte[]]::new(1048576)
            foreach ($entry in $zip.Entries) {
                $inputStream = $entry.Open()
                try {
                    $output = [IO.File]::Open((Join-Path $Destination $entry.FullName), [IO.FileMode]::CreateNew)
                    try {
                        $remaining = $entry.Length
                        while (($count = $inputStream.Read($buffer, 0, $buffer.Length)) -gt 0) {
                            if ($count -gt $remaining) { throw 'Release input entry exceeds its declared length.' }
                            $output.Write($buffer, 0, $count)
                            $remaining -= $count
                        }
                        if ($remaining -ne 0) { throw 'Release input entry ended before its declared length.' }
                    } finally { $output.Dispose() }
                } finally { $inputStream.Dispose() }
            }
        } finally { $zip.Dispose() }
    } finally { $stream.Dispose() }
}
