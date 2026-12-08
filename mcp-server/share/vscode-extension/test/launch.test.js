'use strict';
const assert = require('node:assert/strict');
const { test } = require('node:test');
const { findUv, looksLikeConnectionString, proxyEnv, serverCommand } = require('../launch');

const only = (...files) => (file) => files.includes(file);

test('a connection string starts with postgresql:// and has no spaces', () => {
  assert.ok(looksLikeConnectionString('postgresql://u:p@host:5432/db'));
  assert.ok(looksLikeConnectionString('  postgres://u:p@host/db\n'));
  assert.ok(!looksLikeConnectionString('host:5432/db'));
  assert.ok(!looksLikeConnectionString('postgresql://u:p@host/db and more'));
  assert.ok(!looksLikeConnectionString(undefined));
});

test('uv is taken from PATH first', () => {
  const env = { PATH: '/usr/bin:/opt/tools', HOME: '/home/a' };
  const exists = only('/opt/tools/uv', '/home/a/.local/bin/uv');
  assert.equal(findUv('', { env, platform: 'linux', exists }), '/opt/tools/uv');
});

test('uv is found in its usual folder when PATH lacks it', () => {
  const env = { PATH: '/usr/bin', HOME: '/home/a' };
  assert.equal(findUv('', { env, platform: 'linux', exists: only('/home/a/.local/bin/uv') }), '/home/a/.local/bin/uv');
  assert.equal(findUv('', { env, platform: 'darwin', exists: only('/opt/homebrew/bin/uv') }), '/opt/homebrew/bin/uv');
});

test('on Windows uv is uv.exe, from Path, the profile or WinGet', () => {
  const env = { Path: 'C:\\Windows;C:\\Tools', USERPROFILE: 'C:\\Users\\a', LOCALAPPDATA: 'C:\\Users\\a\\AppData\\Local' };
  const winget = 'C:\\Users\\a\\AppData\\Local\\Microsoft\\WinGet\\Links\\uv.exe';
  assert.equal(findUv('', { env, platform: 'win32', exists: only('C:\\Tools\\uv.exe') }), 'C:\\Tools\\uv.exe');
  assert.equal(
    findUv('', { env, platform: 'win32', exists: only('C:\\Users\\a\\.local\\bin\\uv.exe') }),
    'C:\\Users\\a\\.local\\bin\\uv.exe',
  );
  assert.equal(findUv('', { env, platform: 'win32', exists: only(winget) }), winget);
});

test('a configured uv path is used as it is, and never replaced by another uv', () => {
  const env = { PATH: '/usr/bin', HOME: '/home/a' };
  assert.equal(findUv('/custom/uv', { env, platform: 'linux', exists: only('/custom/uv', '/usr/bin/uv') }), '/custom/uv');
  assert.equal(findUv('/missing/uv', { env, platform: 'linux', exists: only('/usr/bin/uv') }), undefined);
});

test('no uv anywhere gives undefined', () => {
  assert.equal(findUv('', { env: {}, platform: 'linux', exists: () => false }), undefined);
});

test('the server is started with uv run, and tested with --check', () => {
  assert.deepEqual(serverCommand('/bin/uv', '/x/server.py'), { command: '/bin/uv', args: ['run', '/x/server.py'] });
  assert.deepEqual(serverCommand('/bin/uv', '/x/server.py', { check: true }).args, ['run', '/x/server.py', '--check']);
});

test('the proxy setting is passed on only when the environment names no proxy', () => {
  assert.deepEqual(proxyEnv('http://proxy:8012', {}), { HTTPS_PROXY: 'http://proxy:8012', HTTP_PROXY: 'http://proxy:8012' });
  assert.deepEqual(proxyEnv('http://proxy:8012', { HTTPS_PROXY: 'http://other:1' }), {});
  assert.deepEqual(proxyEnv('http://proxy:8012', { https_proxy: 'http://other:1' }), {});
  assert.deepEqual(proxyEnv('', {}), {});
  assert.deepEqual(proxyEnv(undefined, {}), {});
});
