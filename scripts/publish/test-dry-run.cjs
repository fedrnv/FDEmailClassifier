'use strict';

const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const { createHash, generateKeyPairSync } = require('node:crypto');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');

const script = path.join(__dirname, 'dry-run.cjs');
const archive = 'fdemailclassifier-rust-sdk.tar.gz';
const crate = 'fdemailclassifier-1.2.3.crate';
const wheel = 'fdemailclassifier-1.2.3-py3-none-any.whl';
const container = 'fdemailclassifier-server.oci.tar';
const names = [archive, crate, wheel, container];
const hash = (bytes) => createHash('sha256').update(bytes).digest('hex');

function fixture(t) {
    const root = fs.mkdtempSync(path.join(os.tmpdir(), 'fdec053-'));
    t.after(() => {
        for (const name of fs.readdirSync(root)) fs.unlinkSync(path.join(root, name));
        fs.rmdirSync(root);
    });
    const file = (name) => path.join(root, name);
    const plan = {
        schema: 'fdec-code-distribution/v1',
        source_commit: '1234567890abcdef1234567890abcdef12345678',
        version: '1.2.3.4',
        checksums: 'SHA256SUMS',
        targets: {
            github: { tag: 'v1.2.3.4', archives: [archive] },
            crates_io: { name: 'fdemailclassifier', version: '1.2.3', artifact: crate },
            pypi: { name: 'fdemailclassifier', version: '1.2.3', artifact: wheel },
            ghcr: { image: 'ghcr.io/fedrnv/fdemailclassifier:1.2.3.4', artifact: container },
        },
    };
    const sums = names.map((name) => `${hash(name)}  ${name}\n`);
    const write = (name, value) => fs.writeFileSync(file(name), value);
    for (const name of names) write(name, name);
    function run(mode = '--dry-run', overrideManifest = null, extraArgs = []) {
        write('candidate.json', overrideManifest ?? JSON.stringify(plan));
        const snapshot = () => fs.readdirSync(root).sort().map((name) => {
            const info = fs.lstatSync(file(name));
            const value = info.isSymbolicLink() ? fs.readlinkSync(file(name)) : hash(fs.readFileSync(file(name)));
            return [name, value];
        });
        const before = snapshot();
        const result = spawnSync(process.execPath, [script, mode, file('candidate.json'), root, ...extraArgs],
            { encoding: 'utf8' });
        assert.ifError(result.error);
        assert.deepEqual(snapshot(), before);
        return result;
    }
    write('SHA256SUMS', sums.join(''));
    return { file, plan, run, sums, write };
}

test('reports exact local plan and code license notice with issuance disabled', (t) => {
    const { run, sums, plan } = fixture(t);
    const result = run();
    assert.equal(result.status, 0, result.stderr);
    assert.equal(result.stderr, '');
    const report = JSON.parse(result.stdout);
    assert.equal(report.issuance_enabled, false);
    assert.equal(report.mode, 'offline-dry-run');
    assert.equal(report.source_commit, plan.source_commit);
    assert.equal(report.candidate_sha256, hash(JSON.stringify(plan)));
    assert.deepEqual(report.targets, plan.targets);
    assert.deepEqual(report.checksums, { name: 'SHA256SUMS', sha256: hash(sums.join('')) });
    assert.deepEqual(report.artifacts, names.map((name) => ({ name, sha256: hash(name), bytes: name.length })));
    assert.match(report.public_notice, /free of charge under Apache-2.0.*Commercial use.*FDFiles/);
    assert.match(report.public_notice, /Third-party components.*Model weights and datasets are excluded/);
    assert.equal(run().stdout, result.stdout);
});

test('supports an archive-only plan with explicit null registries', (t) => {
    const { plan, run, sums, write } = fixture(t);
    plan.targets.crates_io = plan.targets.pypi = plan.targets.ghcr = null;
    write('SHA256SUMS', sums[0]);
    const result = run();
    assert.equal(result.status, 0, result.stderr);
    assert.deepEqual(JSON.parse(result.stdout).artifacts.map(({ name }) => name), [archive]);
});

const failures = [
    ['malformed JSON', () => {}, /Invalid candidate JSON/, '--dry-run', '{'],
    ['publish mode', () => {}, /Usage:/, '--publish'],
    ['unsupported approval and model fields', ({ plan }) => { plan.approved = { model: true }; }, /candidate fields/],
    ['wrong source SHA', ({ plan }) => { plan.source_commit = 'main'; }, /release identity/],
    ['newline-suffixed source SHA', ({ plan }) => { plan.source_commit += '\n'; }, /release identity/],
    ['newline-suffixed version', ({ plan }) => {
        plan.version += '\n';
        plan.targets.github.tag += '\n';
        plan.targets.ghcr.image += '\n';
    }, /release identity/],
    ['wrong GitHub tag', ({ plan }) => { plan.targets.github.tag = 'latest'; }, /GitHub tag/],
    ['wrong crate version', ({ plan }) => { plan.targets.crates_io.version = '0.0.0'; }, /crates.io target/],
    ['foreign PyPI project', ({ plan }) => { plan.targets.pypi.name = 'other'; }, /PyPI target/],
    ['foreign image namespace', ({ plan }) => { plan.targets.ghcr.image = 'ghcr.io/other/image:1.2.3.4'; }, /GHCR target/],
    ['parent traversal', ({ plan }) => { plan.targets.github.archives = ['../other.zip']; }, /archive filename/],
    ['case-colliding archive', ({ plan }) => { plan.targets.github.archives.push(archive.toUpperCase().replace('.TAR.GZ', '.tar.gz')); }, /duplicate artifact/],
    ['missing checksum', ({ sums, write }) => write('SHA256SUMS', sums.slice(1).join('')), /incomplete/],
    ['extra checksum', ({ sums, write }) => write('SHA256SUMS', sums.join('') + `${hash('extra')}  extra.zip\n`), /checksum entry/],
    ['duplicate checksum', ({ sums, write }) => write('SHA256SUMS', sums.concat(sums[0]).join('')), /checksum entry/],
    ['missing bytes', ({ file }) => fs.unlinkSync(file(archive)), /ENOENT/],
    ['wrong bytes of the same length', ({ write }) => write(archive, archive.toUpperCase()), /checksum mismatch/],
    ['redirected bytes', ({ file }) => {
        fs.renameSync(file(archive), file('renamed'));
        fs.symlinkSync(file('renamed'), file(archive), 'file');
    }, /regular files/],
];

for (const [label, change, diagnostic, mode, manifest] of failures) {
    test(`rejects ${label} with no partial output or file changes`, (t) => {
        const input = fixture(t);
        change(input);
        const result = input.run(mode, manifest);
        assert.equal(result.status, 1, result.stderr);
        assert.equal(result.stdout, '');
        assert.match(result.stderr, diagnostic);
    });
}

const verifier = process.env.FDEC_RELEASE_VERIFIER;
const compatibility = ['x86_64-pc-windows-msvc', 'fdec-c-abi/1', 'gguf/3'];
const evidence = 'a'.repeat(64);

function signingKeys() {
    const { privateKey, publicKey } = generateKeyPairSync('ed25519', {
        privateKeyEncoding: { type: 'pkcs8', format: 'der' },
        publicKeyEncoding: { type: 'spki', format: 'der' },
    });
    // The test keys use the fixed DER wrappers for Ed25519 seed and public bytes.
    return { seed: privateKey.subarray(-32), publicKey: publicKey.subarray(-32) };
}

function signedFixture(t) {
    const input = fixture(t);
    const { file, plan, write } = input;
    const { seed, publicKey } = signingKeys();
    write('seed', seed);
    write('key', publicKey);
    const manifest = {
        schema: 'fdec-artifact-manifest/v1',
        version: '1.2.3+item.4',
        platform: compatibility[0],
        abi: compatibility[1],
        model_format: compatibility[2],
        provenance: { source_commit: plan.source_commit, build_recipe_sha256: evidence },
        artifacts: names.map((name) => ({
            name, kind: 'sdk', bytes: name.length, sha256: hash(name),
            url: `https://assets.example.org/${name}`,
            license_evidence_sha256: evidence,
        })),
    };
    const verifierHash = hash(fs.readFileSync(verifier));
    const args = [
        hash(JSON.stringify(plan)), file('signed.json'), file('signature'),
        verifier, verifierHash, file('key'), ...compatibility,
    ];
    function sign() {
        write('signed.json', JSON.stringify(manifest) + '\n');
        const signed = spawnSync(verifier, [
            'sign', file('signed.json'), path.dirname(file('signed.json')),
            file('seed'), file('signature'), ...compatibility,
        ], { encoding: 'utf8' });
        assert.ifError(signed.error);
        assert.equal(signed.status, 0, signed.stderr);
    }
    return {
        ...input, args, manifest, sign,
        preflight: () => input.run('--signed-dry-run', null, args),
    };
}

test('signed preflight uses the published FDEC-051 executable', {
    skip: verifier ? false : 'Set FDEC_RELEASE_VERIFIER to an offline build of scripts/release',
}, async (t) => {
    await t.test('binds the entire code plan and authenticated evidence with issuance disabled', (t) => {
        const input = signedFixture(t);
        input.sign();
        const checked = input.preflight();
        assert.equal(checked.status, 0, checked.stderr);
        const report = JSON.parse(checked.stdout);
        assert.equal(report.mode, 'offline-signed-dry-run');
        assert.equal(report.issuance_enabled, false);
        assert.equal(report.candidate_sha256, input.args[0]);
        assert.deepEqual(report.targets, input.plan.targets);
        assert.deepEqual(report.artifacts, names.map((name) => ({ name, sha256: hash(name), bytes: name.length })));
        assert.deepEqual(report.signed_manifest, {
            sha256: hash(fs.readFileSync(input.file('signed.json'))),
            signature_sha256: hash(fs.readFileSync(input.file('signature'))),
            trusted_public_key_sha256: hash(fs.readFileSync(input.file('key'))),
            verifier_sha256: input.args[4],
            version: '1.2.3+item.4',
            platform: compatibility[0],
            abi: compatibility[1],
            model_format: compatibility[2],
            build_recipe_sha256: evidence,
            license_evidence: names.map((name) => ({ name, sha256: evidence })),
        });
    });

    const verifiedRejections = [
        ['different source', ({ manifest }) => { manifest.provenance.source_commit = 'b'.repeat(40); }, /Signed version or source/],
        ['different canonical version', ({ manifest }) => { manifest.version = '1.2.3+item.5'; }, /Signed version or source/],
        ['missing signed asset', ({ manifest }) => { manifest.artifacts.pop(); }, /complete candidate/],
        ['extra signed asset', ({ manifest, write }) => {
            const name = 'extra.zip';
            write(name, name);
            manifest.artifacts.push({ ...manifest.artifacts[0], name, bytes: name.length,
                sha256: hash(name), url: `https://assets.example.org/${name}` });
        }, /complete candidate/],
        ['signed model entry', ({ manifest }) => {
            manifest.artifacts[0].kind = 'model';
            manifest.artifacts[0].model_admission_sha256 = 'b'.repeat(64);
        }, /signed model entry/],
    ];
    const inputRejections = [
        ['unapproved candidate', ({ plan }) => { plan.source_commit = 'b'.repeat(40); }, /Approved candidate SHA-256 mismatch/],
        ['unexpected verifier', ({ args }) => { args[4] = 'b'.repeat(64); }, /Trusted verifier SHA-256 mismatch/],
        ['wrong trusted public key', ({ write }) => write('key', signingKeys().publicKey), /FDEC-051 verifier rejected/],
        ['altered signed bytes', ({ file }) => fs.appendFileSync(file('signed.json'), ' '), /FDEC-051 verifier rejected/],
        ['altered detached signature', ({ write }) => write('signature', Buffer.alloc(64)), /FDEC-051 verifier rejected/],
        ['missing signature', ({ file }) => fs.unlinkSync(file('signature')), /ENOENT/],
        ['different expected platform', ({ args }) => { args[6] = 'aarch64-pc-windows-msvc'; }, /FDEC-051 verifier rejected/],
        ['different expected ABI', ({ args }) => { args[7] = 'fdec-c-abi/2'; }, /FDEC-051 verifier rejected/],
        ['different expected model format', ({ args }) => { args[8] = 'gguf/4'; }, /FDEC-051 verifier rejected/],
        ['recomputed unsigned checksum', ({ write, sums }) => {
            const changed = archive.toUpperCase();
            write(archive, changed);
            write('SHA256SUMS', [`${hash(changed)}  ${archive}\n`, ...sums.slice(1)].join(''));
        }, /FDEC-051 verifier rejected/],
    ];
    for (const [cases, signBeforeChange] of [[verifiedRejections, false], [inputRejections, true]]) {
        for (const [label, change, diagnostic] of cases) {
            await t.test(`rejects ${label} and preserves inputs`, (t) => {
                const input = signedFixture(t);
                if (signBeforeChange) input.sign();
                change(input);
                if (!signBeforeChange) input.sign();
                const checked = input.preflight();
                assert.equal(checked.status, 1, checked.stderr);
                assert.equal(checked.stdout, '');
                assert.match(checked.stderr, diagnostic);
            });
        }
    }
});
