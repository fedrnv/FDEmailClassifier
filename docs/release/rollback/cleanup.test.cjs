const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { test } = require('node:test');
const { runInNewContext } = require('node:vm');

const workflowSource = readFileSync(join(__dirname, '../../../.github/workflows/cleanup.yml'), 'utf8')
  .replace(/\r\n/g, '\n');
const template = readFileSync(join(__dirname, 'cleanup.yml'), 'utf8').replace(/\r\n/g, '\n');
assert.equal(workflowSource, template, 'Installed workflow must match the reviewed template');
const [workflow, body] = workflowSource.split("          node <<'NODE'\n");
assert.ok(body?.endsWith('          NODE\n'), 'Workflow must have one inline Node command');
const script = body.slice(0, -'          NODE\n'.length).replace(/^ {10}/gm, '');
const env = {
  GH_TOKEN: 'synthetic-only',
  GH_REPOSITORY: 'example/classifier',
  GH_REPOSITORY_ID: '123',
};
const path = 'https://api.github.com/repos/example/classifier/actions/artifacts';
const first = path + '?per_page=100';
const second = 'https://api.github.com/repositories/123/actions/artifacts?per_page=100&page=2';
const next = '<' + second + '>; rel="next"';
const now = Date.parse('2026-03-20T01:02:03.456Z');
const old = '2026-03-10T01:02:03.455Z';
const cutoff = '2026-03-10T01:02:03.456Z';
const fresh = '2026-03-10T01:02:03.457Z';

function artifact(id, created_at = old) {
  return { id, created_at };
}

function list(artifacts, total_count = artifacts.length, link = null) {
  return {
    status: 200,
    headers: new Headers(link ? { Link: link } : {}),
    json: async () => ({ artifacts, total_count }),
  };
}

async function run(responses, options = env) {
  const calls = [];
  const output = [];
  const errors = [];
  const state = { env: options };
  let clockReads = 0;
  class Clock extends Date {
    static now() {
      clockReads += 1;
      return now + (clockReads - 1) * 86_400_000;
    }
  }
  await runInNewContext(script, {
    AbortSignal,
    Date: Clock,
    URL,
    process: state,
    console: {
      log: message => output.push(message),
      error: message => errors.push(message),
    },
    fetch: async (url, request) => {
      const expected = responses[calls.length];
      calls.push(request.method + ' ' + url.href);
      assert.ok(expected, 'Unexpected extra request');
      assert.equal(request.method, expected.method);
      assert.equal(url.href, expected.url);
      assert.equal(request.redirect, 'error');
      assert.equal(request.headers.Authorization, 'Bearer synthetic-only');
      assert.equal(request.headers['X-GitHub-Api-Version'], '2026-03-10');
      return expected.response;
    },
  });
  assert.equal(clockReads, 1, 'Workflow must read the cutoff clock exactly once');
  assert.equal(calls.length, responses.length, 'Unexpected number of requests');
  return { output, errors, exitCode: state.exitCode };
}

const get = (url, response) => ({ method: 'GET', url, response });
const remove = (id, status) => ({ method: 'DELETE', url: path + '/' + id, response: { status } });

test('manual-only workflow requests Actions write and runs only inline Node', () => {
  assert.equal(workflow, [
    "name: Clean up old Actions artifacts",
    "",
    "on:",
    "  workflow_dispatch:",
    "",
    "permissions:",
    "  actions: write",
    "",
    "concurrency:",
    "  group: actions-artifact-cleanup",
    "  cancel-in-progress: false",
    "",
    "jobs:",
    "  cleanup:",
    "    runs-on: ubuntu-24.04",
    "    timeout-minutes: 15",
    "    steps:",
    "      - name: Delete Actions artifacts older than ten days",
    "        shell: bash",
    "        env:",
    "          GH_TOKEN: ${{ github.token }}",
    "          GH_REPOSITORY: ${{ github.repository }}",
    "          GH_REPOSITORY_ID: ${{ github.repository_id }}",
    "        run: |",
  ].join('\n') + '\n');
  assert.equal(workflowSource.split("          node <<'NODE'\n").length, 2);
});

test('lists all pages before deleting, keeps the exact cutoff and newer, and tolerates 404', async () => {
  const result = await run([
    get(first, list([artifact(1), artifact(2, cutoff)], 5, next)),
    get(second, list([artifact(3, fresh), artifact(4, '2026-03-09T01:02:03Z'),
      artifact(5, '2026-03-10T01:02:04Z')], 5, '<' + first + '>; rel="prev"')),
    remove(1, 404),
    remove(4, 204),
  ]);
  assert.equal(result.exitCode, undefined);
  assert.deepEqual(result.errors, []);
  assert.deepEqual(result.output, ['Cutoff ' + cutoff + ': 1 deleted, 1 already absent, 3 retained']);
});

test('does not request deletion for an empty inventory', async () => {
  const result = await run([get(first, list([]))]);
  assert.equal(result.exitCode, undefined);
  assert.deepEqual(result.errors, []);
});

test('rejects missing token and malformed repository context before any call', async () => {
  for (const options of [{ ...env, GH_TOKEN: '' }, { ...env, GH_REPOSITORY: 'example/../other' },
    { ...env, GH_REPOSITORY_ID: '' }]) {
    const result = await run([], options);
    assert.equal(result.exitCode, 1);
    assert.deepEqual(result.errors, ['Missing or invalid cleanup configuration']);
  }
});

test('never deletes when later inventory is malformed or an API listing fails', async () => {
  for (const [response, error] of [
    [{ status: 403 }, 'Artifact list failed (HTTP 403)'],
    [{ status: 404 }, 'Artifact list failed (HTTP 404)'],
    [list([artifact(2, '2026-02-31T01:02:03Z')], 2), 'Invalid UTC creation time for artifact 2'],
    [list([artifact(2, '2026-03-01T01:02:03+01:00')], 2), 'Invalid UTC creation time for artifact 2'],
    [list([artifact(1)], 2), 'Invalid or repeated artifact ID'],
    [list([artifact('2')], 2), 'Invalid or repeated artifact ID'],
    [list([artifact(2)], 3), 'Invalid or changing artifact inventory'],
    [list([], 2), 'Incomplete artifact inventory'],
    [list([], 2, next), 'Repeated artifact page'],
    [{ status: 200, json: async () => ({}) }, 'Invalid or changing artifact inventory'],
  ]) {
    const result = await run([
      get(first, list([artifact(1)], 2, next)),
      get(second, response),
    ]);
    assert.equal(result.exitCode, 1);
    assert.deepEqual(result.errors, [error]);
  }
});

test('rejects a pagination link outside the same repository before sending another request', async () => {
  for (const url of [
    'https://elsewhere.invalid/repos/example/classifier/actions/artifacts?page=2',
    'https://api.github.com/repositories/456/actions/artifacts?page=2',
    'https://invalid@api.github.com/repositories/123/actions/artifacts?page=2',
  ]) {
    const result = await run([get(first, list([artifact(1)], 2, '<' + url + '>; rel="next"'))]);
    assert.equal(result.exitCode, 1);
    assert.deepEqual(result.errors, ['Artifact pagination left the repository endpoint']);
  }
});

test('stops issuing deletes after a non-404 deletion error', async () => {
  for (const status of [200, 401, 403, 429, 500]) {
    const result = await run([
      get(first, list([artifact(1), artifact(2), artifact(3)])),
      remove(1, 204),
      remove(2, status),
    ]);
    assert.equal(result.exitCode, 1);
    assert.deepEqual(result.errors, ['Artifact 2 delete failed (HTTP ' + status +
      ') after 1 successful deletions']);
  }
});
