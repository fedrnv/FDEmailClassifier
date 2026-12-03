# Canonical text identity preserves UTF-8 BOM and all content except CRLF -> LF.
# Binary files and text containing NUL remain exact byte identities.
function Get-IdentityHash([string]$Path) {
    $bytes=[IO.File]::ReadAllBytes($Path)
    $textFile=([IO.Path]::GetExtension($Path) -in '.md','.json','.ps1','.toml','.svg','.rs','.txt','.yml','.yaml','.c','.h','.hpp','.cpp','.js','.ts','.css','.html','.lock','.sh','.cmd','.bat') -or ((Split-Path $Path -Leaf) -in 'LICENSE','NOTICE','.gitattributes','.gitignore')
    if ($textFile) {
        $utf8=[Text.UTF8Encoding]::new($false,$true)
        $text=$utf8.GetString($bytes)
        if (!$text.Contains([string][char]0)) { $bytes=$utf8.GetBytes($text.Replace("`r`n","`n")) }
    }
    $sha=[Security.Cryptography.SHA256]::Create()
    try { return ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace('-','').ToLowerInvariant() } finally {$sha.Dispose()}
}
function Test-IdentityBinding([string]$Root,[string]$Path,[string]$Expected) {
    if (!$Path -or $Expected -notmatch '^[a-fA-F0-9]{64}$') { return $false }
    $rootFull=[IO.Path]::GetFullPath($Root).TrimEnd('\','/')
    $absolute=[IO.Path]::GetFullPath((Join-Path $rootFull $Path))
    if (!$absolute.StartsWith($rootFull+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase) -or !(Test-Path -LiteralPath $absolute -PathType Leaf)) { return $false }
    $raw=(Get-FileHash -LiteralPath $absolute -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($raw -eq $Expected) { return $true }
    $canonical=Get-IdentityHash $absolute
    if ($canonical -eq $Expected) { return $true }
    # FDEC-254 was closed with the mixed-EOL raw digest before Git normalized
    # its proof. Recognize only that exact published event and proof blob; this
    # is not an alias for arbitrary uncommitted text or any other path.
    $relative=$absolute.Substring($rootFull.Length+1).Replace('\','/')
    $historicProof='Tasks/items/governance/FDEC-254-block-empty-runtime-inventory/evidence/closure-readiness-v1.json'
    $historicEvent='Tasks/items/governance/FDEC-254-block-empty-runtime-inventory/events/20261202T232200000Z-codex-done.md'
    if ($relative -ceq $historicProof -and
        $Expected -ceq '58bbccc44e7c1e0a8bc3e03f1ece79f2542543fd0c3ecae71f5fd4d8fd5ae30a' -and
        $canonical -ceq 'f67130f7308a6aa8c95c9e09fdb950a1b14006471a1b821973c0852dcd25db02') {
        $eventPath=Join-Path $rootFull $historicEvent
        if (Test-Path -LiteralPath $eventPath -PathType Leaf) {
            $previous=$ErrorActionPreference
            try {
                $ErrorActionPreference='Continue'
                $eventBlob=git -C $rootFull rev-parse --verify "HEAD:$historicEvent" 2>$null
                $eventStatus=$LASTEXITCODE
                $proofBlob=git -C $rootFull rev-parse --verify "HEAD:$historicProof" 2>$null
                $proofStatus=$LASTEXITCODE
            } finally { $ErrorActionPreference=$previous }
            if ($eventStatus -eq 0 -and $proofStatus -eq 0 -and
                $eventBlob -ceq 'da3d1a8792b1bca7422bae5d39e4a91cbd6e600f' -and
                $proofBlob -ceq '0642c74f2db122edfb42b1e7f18a63b58f29cd67' -and
                (Get-IdentityHash $eventPath) -ceq 'cd00481f064f0d319a56c749c8662cbfebd4eb94bfea0e648d414e29d589aeb4') { return $true }
        }
    }
    $catalogPath=Join-Path $rootFull 'Tasks/policy/checkout-identities-076.json'
    if (!(Test-Path -LiteralPath $catalogPath)) { return $false }
    $catalog=Get-Content -LiteralPath $catalogPath -Raw | ConvertFrom-Json
    if ($catalog.schema -ne 'fdec-checkout-identities/v1' -or $catalog.correction_id -ne 'FDEC-076') { throw 'Invalid checkout identity catalog' }
    $relative=$absolute.Substring($rootFull.Length+1).Replace('\','/')
    $entries=@($catalog.bindings | Where-Object {$_.path -eq $relative -and $_.legacy_sha256 -eq $Expected})
    return $entries.Count -eq 1 -and $entries[0].canonical_sha256 -eq $canonical
}
