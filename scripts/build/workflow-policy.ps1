# SPDX-License-Identifier: Apache-2.0
# FDEC-050, FDEC-054, FDEC-052 and FDEC-343 pin the hosted command graphs.
# See README.md and docs/release/fdupdate/README.md for the graph boundaries.
function Assert-HostedBuildGraph([string]$Root) {
    $Root = (Resolve-Path -LiteralPath $Root).Path
    $metadata = Get-Item -LiteralPath (Join-Path $Root '.github') -Force -ErrorAction SilentlyContinue
    $workflows = Get-Item -LiteralPath (Join-Path $Root '.github/workflows') -Force -ErrorAction SilentlyContinue
    foreach ($directory in @($metadata,$workflows)) {
        if ($directory -and (!$directory.PSIsContainer -or ($directory.Attributes -band [IO.FileAttributes]::ReparsePoint))) {
            throw "Unreviewed hosted workflow location: $($directory.FullName)"
        }
    }
    $entries = @(if ($workflows) { Get-ChildItem -LiteralPath $workflows.FullName -Force })
    $publishedWorkflows = @(git -C $Root ls-tree -r --name-only HEAD -- .github/workflows)
    if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect published hosted workflow inventory' }
    $indexedWorkflows = @(git -C $Root ls-files --stage -- .github/workflows)
    if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect indexed hosted workflow inventory' }
    $indexedPaths = @(foreach ($line in $indexedWorkflows) {
        if ($line -cnotmatch '^100(644|755) [a-f0-9]+ 0\t(\.github/workflows/(?:build|cleanup|stage-sdk|publish)\.yml)$') {
            throw 'Unreviewed hosted workflow inventory'
        }
        $Matches[2]
    })
    foreach ($path in $publishedWorkflows) {
        if ($path -cnotin $indexedPaths) { throw "Missing reviewed hosted workflow: $path" }
    }
    $checkoutPaths = @($entries | ForEach-Object { '.github/workflows/' + $_.Name })
    if ($checkoutPaths.Count -ne $indexedPaths.Count -or
        @($checkoutPaths | Where-Object { $_ -cnotin $indexedPaths }).Count) {
        throw 'Checkout and indexed hosted workflow inventories differ'
    }
    # The repository validator also reads pre-workflow historical snapshots.
    if (!$indexedPaths.Count) { return }
    if ('.github/workflows/build.yml' -cnotin $indexedPaths) {
        throw 'Unreviewed hosted workflow inventory'
    }

    $reviewed = @{
        '.github/workflows/build.yml' = 'ead8825df62a72e5d59cfab923ee889c77a1d1abb8b8110449c1605aed05de52'
        'scripts/build/package.ps1' = '148352591fc6cb67219272436ed06f8690c1be4bd4a1066c4f16958421f57ea4'
        'scripts/build/maturin.txt' = 'a3f6b4a3ec0d3b340903da1296757c00187ccfd243cc611a05a75ddfb6e019c3'
        'scripts/build/CMakeLists.txt' = '487dc98ac080ab11a3914c251737f7c44dd5720af8739d8657409b0123dddae1'
        'scripts/build/consumer.c' = '5b204faef2f17b287a5dab645974ba038c1f5dd5427c60acf74ec562c8065c75'
        'scripts/build/consumer.cpp' = 'd503be94c404b446fa8efba004f6fd735ff45b5f861eee00b7a1d2080aae05dd'
        'Cargo.toml' = 'd3ff03adddb098e9e8b60163181ae6b9fe83884ab65eaaba95670912cd700137'
        'Cargo.lock' = '75a575071b7a0958244f349204c82fb2ec4d1c35ad3ae200c86c1702a9fb6182'
        'rust-toolchain.toml' = 'e879701472a698533f43f54989bbf5f3101eb0503472159d32633f3bb8a13fdf'
        'crates/core/Cargo.toml' = '02026d47bb22074c1feff8778f05979d084d687e5751dda6e5efada9e3dec994'
        'crates/core/build.rs' = 'a4233d0a4dbb19aba01ec120e07de5130a5f478d3bd17d15d8e70323705a99b4'
        'crates/core/src/inference/private_guard_build.rs' = '540525f2056f84e930f17c508acfbc5982fef528ae931ef052b1906e7f10134e'
        'crates/core/src/inference/private_shared_guard_build.rs' = '50fa324527e306f8e7bae345ed6e39c76d3951597a5b4eab4a7661897c1376e5'
        'crates/core/src/inference/source_integrity.rs' = 'b982ae121717761a1086bff2ee234871bd32330f0486283c475ce97928fe6568'
        'crates/ffi/Cargo.toml' = '321887a2737e28d3f69c7e8c0a4f90fe5bfefa2e2a9fce21b99e743e17976cf5'
        'crates/server/Cargo.toml' = '6cb541fe6025b33adc98c84901571e713258908d119ac5291a9db0739b50a15e'
        'examples/rust/Cargo.toml' = '03a4236967aaa4ca12690350a617aab0bbd70ea75f9d1466b7548b3e93d574e1'
        'bindings/python/Cargo.toml' = '98a2018428fc4085ff74f090746b5fd20a2da21166388df28440402f253b69f1'
        'bindings/python/Cargo.lock' = '18eec4b9f9c99af735ead6287fb5eb5b27934f236e2630442c36b7312e5eaf0b'
        'bindings/python/pyproject.toml' = 'c2e35fc15095d9577b97306d2b29c4592b2bda0ad010daead8aac1c18fc5da0a'
        'include/fdemailclassifier.h' = '613bc40f9cc67e2174cae456f0338c0ede70fc495568cb278229fca6256e9c32'
        'bindings/cpp/fdemailclassifier.hpp' = '1649e987d425ffae1658bf4fc73d350a22e5a2c6376009b6816278a55af4424b'
    }
    if ('.github/workflows/cleanup.yml' -cin $indexedPaths) {
        # This workflow has one inline command and does not check out source.
        $reviewed['.github/workflows/cleanup.yml'] = '1855f5f17d7a66d2cc8b4597b8d2665228f189002b8c478b18770f55efdf5795'
    }

    # Exact staging and optional publication graphs share the ZIP readers.
    $publicationInputs = @{}
    if ('.github/workflows/stage-sdk.yml' -cin $indexedPaths) {
        $publicationInputs['docs/release/fdupdate/sdk-staging-input.json'] = 'd613e11ca6621a60c7f17851bc5fa5fa8c5ac26d85babda4f308158004d34500'
        $publicationInputs['docs/release/fdupdate/model-staging-input.json'] = '4baae6b3b91e225cae4c4a296743b39a88eddac0e3a6d16b52db4f35647dfac6'
        $publicationInputs['.github/workflows/stage-sdk.yml'] = '0b905197ac78a2738d506fe07334946485d4e6987dfdca08ed29424b0aebfb71'
    }
    if ('.github/workflows/stage-sdk.yml' -cin $indexedPaths -or
        '.github/workflows/publish.yml' -cin $indexedPaths) {
        $publicationInputs['docs/release/fdupdate/GitHub-ReleaseInputs.ps1'] = 'ab5aa36d66eca0b378cc2baf5220cb503cdf9b4e02ebda406356ead2ac758943'
        $publicationInputs['docs/release/fdupdate/Get-ReleaseInputs.ps1'] = '1d8b7494e944f614b3fdfe6dade0d88fafe301b7fdeddecfae4c4abb8af1dd2b'
    }
    if ('.github/workflows/publish.yml' -cin $indexedPaths) {
        $publicationInputs['.github/workflows/publish.yml'] = '113872fe6837275b50524f690d6cf3c5ea9b1ccfd929153e2e2b56db89452717'
        $publicationInputs['docs/release/fdupdate/fdupdate-release.yml'] = '113872fe6837275b50524f690d6cf3c5ea9b1ccfd929153e2e2b56db89452717'
        $publicationInputs['docs/release/fdupdate/Stage-Release.ps1'] = '5d1eee0d402c59ebfda5dc24d5f890cba4df35524bc2ea20649c0ac4f22c3802'
    }
    foreach ($path in $publicationInputs.Keys) { $reviewed[$path] = $publicationInputs[$path] }

    $indexedInputs = @(git -C $Root ls-files --stage -- @($reviewed.Keys))
    if ($LASTEXITCODE -ne 0 -or $indexedInputs.Count -ne $reviewed.Count) {
        throw 'Missing or unmerged indexed hosted build inputs'
    }
    $indexedBlobs = @{}
    foreach ($line in $indexedInputs) {
        if ($line -cnotmatch '^100(644|755) ([a-f0-9]+) 0	(.+)$') {
            throw "Unreviewed indexed hosted build input: $line"
        }
        $indexedBlobs[$Matches[3]] = $Matches[2]
    }

    foreach ($path in $reviewed.Keys) {
        $fullPath = Join-Path $Root $path
        $entry = Get-Item -LiteralPath $fullPath -Force -ErrorAction SilentlyContinue
        if (!$entry -or $entry.PSIsContainer -or ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Missing or redirected hosted build input: $path"
        }
        $directory = $entry.Directory
        while ($directory.FullName -ne $Root) {
            if ($directory.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                throw "Redirected hosted build input directory: $path"
            }
            $directory = $directory.Parent
        }
        if ($publicationInputs.ContainsKey($path)) {
            # The stager and upstream evidence consume exact bytes.
            $digest = (Get-FileHash -LiteralPath $fullPath -Algorithm SHA256).Hash.ToLowerInvariant()
            $gitHashMode = '--no-filters'
        } else {
            $digest = Get-IdentityHash $fullPath
            $gitHashMode = "--path=$path"
        }
        if ($digest -cne $reviewed[$path]) {
            throw "Unreviewed hosted build input: $path"
        }
        $workingBlob = git -C $Root hash-object $gitHashMode -- $fullPath
        if ($LASTEXITCODE -ne 0 -or $workingBlob -cne $indexedBlobs[$path]) {
            throw "Indexed hosted build input differs from reviewed checkout: $path"
        }
    }

    # Cargo can pick up an implicit build script or an ancestor .cargo
    # configuration even when neither is named on the command line.
    $implicit = @('build.rs','crates/ffi/build.rs','crates/server/build.rs',
        'examples/rust/build.rs','bindings/python/build.rs','rust-toolchain',
        'bindings/rust-toolchain','bindings/rust-toolchain.toml',
        'bindings/python/rust-toolchain','bindings/python/rust-toolchain.toml',
        '.cargo','bindings/.cargo','bindings/python/.cargo','scripts/build/CMakePresets.json',
        'scripts/build/CMakeUserPresets.json')
    $indexedImplicit = @(git -C $Root ls-files -- @implicit)
    if ($LASTEXITCODE -ne 0 -or $indexedImplicit.Count) {
        throw 'Unreviewed indexed implicit hosted build input'
    }
    foreach ($path in $implicit) {
        if (Get-Item -LiteralPath (Join-Path $Root $path) -Force -ErrorAction SilentlyContinue) {
            throw "Unreviewed implicit hosted build input: $path"
        }
    }
}
