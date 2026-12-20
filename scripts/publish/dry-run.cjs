'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { createHash } = require('node:crypto');
const { spawnSync } = require('node:child_process');

const filename = /^[A-Za-z0-9][A-Za-z0-9_.+-]{0,199}$/;
const repository = 'fedrnv/FDEmailClassifier';
const notice = 'FDEmailClassifier code is available free of charge under Apache-2.0. Commercial use, including integration with FDFiles, is allowed under applicable license terms. Third-party components retain their own terms. Model weights and datasets are excluded and require separate review and approval.';

function requireInput(condition, message) {
    if (!condition) throw new Error(message);
}

function fields(value, expected, label) {
    requireInput(value && typeof value === 'object' && !Array.isArray(value) &&
        Object.keys(value).length === expected.length &&
        expected.every((key) => Object.hasOwn(value, key)), `Invalid ${label} fields`);
}

function matches(value, pattern) {
    return typeof value === 'string' && pattern.exec(value)?.[0] === value;
}

function readRegular(file, maxBytes, consume) {
    const before = fs.lstatSync(file, { bigint: true });
    requireInput(before.isFile() && fs.realpathSync(file) === file, 'Use direct paths to regular files');
    const descriptor = fs.openSync(file, 'r');
    try {
        const opened = fs.fstatSync(descriptor, { bigint: true });
        requireInput(opened.isFile() && before.dev === opened.dev && before.ino === opened.ino &&
            opened.size > 0n && opened.size <= BigInt(maxBytes), 'Invalid file identity or length');
        const result = consume(descriptor, Number(opened.size));
        const after = fs.fstatSync(descriptor, { bigint: true });
        requireInput(after.size === opened.size && after.mtimeNs === opened.mtimeNs &&
            after.ctimeNs === opened.ctimeNs, 'File changed during verification');
        return result;
    } finally {
        fs.closeSync(descriptor);
    }
}

function readBytes(file, maxBytes) {
    return readRegular(file, maxBytes, (descriptor, size) => {
        const bytes = fs.readFileSync(descriptor);
        requireInput(bytes.length === size, 'Document changed during verification');
        return bytes;
    });
}

function sha256(bytes) {
    return createHash('sha256').update(bytes).digest('hex');
}

function readDocument(file) {
    const bytes = readBytes(file, 64 * 1024);
    return {
        text: new TextDecoder('utf-8', { fatal: true }).decode(bytes),
        sha256: sha256(bytes),
    };
}

function verifyAsset(file, expected, message = 'Asset checksum mismatch') {
    return readRegular(file, Number.MAX_SAFE_INTEGER, (descriptor, size) => {
        const digest = createHash('sha256');
        const buffer = Buffer.alloc(64 * 1024);
        let remaining = size;
        while (remaining > 0) {
            const count = fs.readSync(descriptor, buffer, 0, Math.min(remaining, buffer.length), null);
            requireInput(count > 0, 'Asset changed during verification');
            digest.update(buffer.subarray(0, count));
            remaining -= count;
        }
        requireInput(digest.digest('hex') === expected, message);
        return size;
    });
}

function validateTargets(targets, version) {
    fields(targets, ['github', 'crates_io', 'pypi', 'ghcr'], 'target');
    fields(targets.github, ['tag', 'archives'], 'GitHub target');
    requireInput(targets.github.tag === `v${version}` &&
        Array.isArray(targets.github.archives) && targets.github.archives.length > 0,
        'GitHub tag or archive list does not match the candidate');
    const archives = targets.github.archives;
    requireInput(archives.every((name) => matches(name, filename) && /\.(tar\.gz|zip)$/.test(name)),
        'Invalid GitHub archive filename');

    const assets = [...archives];
    if (targets.crates_io !== null) {
        const crate = targets.crates_io;
        fields(crate, ['name', 'version', 'artifact'], 'crates.io target');
        requireInput(matches(crate.name, /^fdemailclassifier(?:-[a-z0-9]+)*$/) &&
            matches(crate.version, /^\d+\.\d+\.\d+(?:-[a-zA-Z0-9.-]+)?$/) &&
            crate.artifact === `${crate.name}-${crate.version}.crate`, 'Invalid crates.io target');
        assets.push(crate.artifact);
    }
    if (targets.pypi !== null) {
        const python = targets.pypi;
        fields(python, ['name', 'version', 'artifact'], 'PyPI target');
        requireInput(python.name === 'fdemailclassifier' &&
            matches(python.version, /^\d+(?:\.\d+)+(?:[a-z]+\d+)?$/) &&
            matches(python.artifact, filename) && python.artifact.endsWith('.whl') &&
            python.artifact.startsWith(`${python.name}-${python.version}-`), 'Invalid PyPI target');
        assets.push(python.artifact);
    }
    if (targets.ghcr !== null) {
        const container = targets.ghcr;
        fields(container, ['image', 'artifact'], 'GHCR target');
        requireInput(container.image === `ghcr.io/fedrnv/fdemailclassifier:${version}` &&
            matches(container.artifact, filename) && container.artifact.endsWith('.oci.tar'),
            'Invalid GHCR target');
        assets.push(container.artifact);
    }
    requireInput(assets.every((name) => matches(name, filename) &&
        !/^(?:con|prn|aux|nul|com[0-9]|lpt[0-9])\./i.test(name)) &&
        new Set(assets.map((name) => name.toLowerCase())).size === assets.length,
        'Invalid or duplicate artifact filename');
    return assets;
}

function prepare(manifestPath, inbox, expectedCandidate) {
    const document = readDocument(path.resolve(manifestPath));
    if (expectedCandidate !== undefined) {
        requireInput(document.sha256 === expectedCandidate, 'Approved candidate SHA-256 mismatch');
    }
    let plan;
    try {
        plan = JSON.parse(document.text);
    } catch {
        throw new Error('Invalid candidate JSON');
    }
    fields(plan, ['schema', 'source_commit', 'version', 'checksums', 'targets'], 'candidate');
    requireInput(plan.schema === 'fdec-code-distribution/v1' &&
        matches(plan.source_commit, /^[a-f0-9]{40}$/) && !/^0+$/.test(plan.source_commit) &&
        matches(plan.version, /^(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){3}$/) &&
        plan.checksums === 'SHA256SUMS', 'Invalid release identity or checksum filename');
    const names = validateTargets(plan.targets, plan.version);
    const directory = path.resolve(inbox);
    requireInput(fs.lstatSync(directory).isDirectory() && fs.realpathSync(directory) === directory,
        'Use a direct path to the artifact directory');
    const checksums = readDocument(path.join(directory, plan.checksums));
    const entries = new Map();
    for (const line of checksums.text.replace(/\r\n/g, '\n').replace(/\n$/, '').split('\n')) {
        const entry = /^([a-f0-9]{64}) [ *]([A-Za-z0-9][A-Za-z0-9_.+-]{0,199})$/.exec(line);
        requireInput(entry && entry[0] === line && names.includes(entry[2]) && !entries.has(entry[2]),
            'Invalid, unexpected or duplicate checksum entry');
        entries.set(entry[2], entry[1]);
    }
    requireInput(entries.size === names.length, 'Checksum inventory is incomplete');
    const artifacts = names.map((name) => ({
        name,
        sha256: entries.get(name),
        bytes: verifyAsset(path.join(directory, name), entries.get(name)),
    }));
    return {
        mode: 'offline-dry-run',
        issuance_enabled: false,
        candidate_sha256: document.sha256,
        source_commit: plan.source_commit,
        version: plan.version,
        github_repository: repository,
        targets: plan.targets,
        checksums: { name: plan.checksums, sha256: checksums.sha256 },
        artifacts,
        public_notice: notice,
    };
}

function attest(result, inbox, [manifestPath, signaturePath, verifierPath, verifierHash, keyPath, platform, abi, modelFormat]) {
    requireInput(matches(verifierHash, /^[a-f0-9]{64}$/), 'Invalid trusted verifier SHA-256');
    const verifier = path.resolve(verifierPath);
    const manifestFile = path.resolve(manifestPath);
    const signatureFile = path.resolve(signaturePath);
    const keyFile = path.resolve(keyPath);
    const manifestBytes = readBytes(manifestFile, 1024 * 1024);
    const signature = readBytes(signatureFile, 64);
    const key = readBytes(keyFile, 32);
    verifyAsset(verifier, verifierHash, 'Trusted verifier SHA-256 mismatch');

    const check = spawnSync(verifier, [
        'verify', manifestFile, path.resolve(inbox), keyFile, signatureFile, platform, abi, modelFormat,
    ], { stdio: 'ignore', windowsHide: true });
    requireInput(!check.error && check.status === 0, 'FDEC-051 verifier rejected the signed inputs or failed to run');
    requireInput(manifestBytes.equals(readBytes(manifestFile, 1024 * 1024)) &&
        signature.equals(readBytes(signatureFile, 64)) && key.equals(readBytes(keyFile, 32)),
        'Signed verification inputs changed during verification');

    const manifest = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(manifestBytes));
    const [major, release, epic, item] = result.version.split('.');
    const version = `${major}.${release}.${epic}+item.${item}`;
    requireInput(manifest.version === version && manifest.provenance.source_commit === result.source_commit,
        'Signed version or source does not match the candidate');
    requireInput(manifest.artifacts.every(({ kind }) => kind !== 'model'), 'Code-only plan contains a signed model entry');
    const signed = new Map(manifest.artifacts.map((artifact) => [artifact.name, artifact]));
    requireInput(signed.size === result.artifacts.length && result.artifacts.every(({ name, sha256, bytes }) => {
        const entry = signed.get(name);
        return entry && entry.sha256 === sha256 && entry.bytes === bytes;
    }), 'Signed artifact inventory does not match the complete candidate');

    return {
        ...result,
        mode: 'offline-signed-dry-run',
        signed_manifest: {
            sha256: sha256(manifestBytes),
            signature_sha256: sha256(signature),
            trusted_public_key_sha256: sha256(key),
            verifier_sha256: verifierHash,
            version, platform, abi, model_format: modelFormat,
            build_recipe_sha256: manifest.provenance.build_recipe_sha256,
            license_evidence: result.artifacts.map(({ name }) => ({
                name,
                sha256: signed.get(name).license_evidence_sha256,
            })),
        },
    };
}

try {
    const [mode, candidatePath, inbox, expectedCandidate, ...signedArgs] = process.argv.slice(2);
    const signed = mode === '--signed-dry-run';
    requireInput((mode === '--dry-run' && process.argv.length === 5) ||
        (signed && signedArgs.length === 8 && matches(expectedCandidate, /^[a-f0-9]{64}$/)),
        'Usage: node scripts/publish/dry-run.cjs --dry-run CANDIDATE ASSET_DIR\n' +
        '       node scripts/publish/dry-run.cjs --signed-dry-run CANDIDATE ASSET_DIR CANDIDATE_SHA256 ' +
        'SIGNED_MANIFEST SIGNATURE TRUSTED_VERIFIER VERIFIER_SHA256 TRUSTED_PUBLIC_KEY PLATFORM ABI MODEL_FORMAT');
    const plan = prepare(candidatePath, inbox, expectedCandidate);
    const result = signed ? attest(plan, inbox, signedArgs) : plan;
    process.stdout.write(`${JSON.stringify(result, null, 2)}\n`);
} catch (error) {
    // Filesystem errors can include local paths. Report their codes only.
    process.stderr.write(`Distribution dry run stopped: ${error.code || error.message}\n`);
    process.exitCode = 1;
}
