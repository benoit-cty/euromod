'use strict';
// What the extension decides without VS Code: where uv is and how the server is started.

const fs = require('node:fs');
const nodePath = require('node:path');

const UV_DOCS = 'https://docs.astral.sh/uv/getting-started/installation/';

/** @param {string} file */
function isFile(file) {
  try {
    return fs.statSync(file).isFile();
  } catch {
    return false;
  }
}

/**
 * Whether the text can be a PostgreSQL connection string.
 * @param {unknown} value
 */
function looksLikeConnectionString(value) {
  return /^postgres(ql)?:\/\/\S+$/.test(String(value ?? '').trim());
}

/**
 * The uv program: the configured one, else the first on PATH, else the usual
 * install folders. VS Code started from the desktop does not always have the
 * shell's PATH, hence the last step.
 * @param {string | undefined} configured the `nomosLegislation.uvPath` setting
 * @param {{ env?: Record<string, string | undefined>, platform?: string, exists?: (file: string) => boolean }} [system]
 * @returns {string | undefined}
 */
function findUv(configured, { env = process.env, platform = process.platform, exists = isFile } = {}) {
  if (configured) return exists(configured) ? configured : undefined;
  const windows = platform === 'win32';
  const path = windows ? nodePath.win32 : nodePath.posix;
  const home = windows ? env.USERPROFILE : env.HOME;
  const folders = String(env.PATH ?? env.Path ?? '')
    .split(path.delimiter)
    .filter(Boolean);
  if (home) folders.push(path.join(home, '.local', 'bin'), path.join(home, '.cargo', 'bin'));
  if (windows && env.LOCALAPPDATA) folders.push(path.join(env.LOCALAPPDATA, 'Microsoft', 'WinGet', 'Links'));
  if (!windows) folders.push('/opt/homebrew/bin', '/usr/local/bin');
  return folders.map((folder) => path.join(folder, windows ? 'uv.exe' : 'uv')).find(exists);
}

/**
 * The command line that starts the server, or tests the setup with --check.
 * @param {string} uv
 * @param {string} serverFile
 * @param {{ check?: boolean }} [options]
 */
function serverCommand(uv, serverFile, { check = false } = {}) {
  return { command: uv, args: ['run', serverFile, ...(check ? ['--check'] : [])] };
}

/**
 * uv downloads the server's packages on its first run: hand it VS Code's proxy
 * setting when the environment names no proxy itself.
 * @param {string | undefined} httpProxySetting the `http.proxy` setting
 * @param {Record<string, string | undefined>} [env]
 * @returns {Record<string, string>}
 */
function proxyEnv(httpProxySetting, env = process.env) {
  if (!httpProxySetting || env.HTTPS_PROXY || env.https_proxy) return {};
  return { HTTPS_PROXY: httpProxySetting, HTTP_PROXY: httpProxySetting };
}

module.exports = { UV_DOCS, findUv, looksLikeConnectionString, proxyEnv, serverCommand };
