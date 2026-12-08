#!/usr/bin/env node
'use strict';
// Builds the .vsix. The server and the licence live once in the repository and
// are copied in here (both copies are git-ignored); `--copy` stops after that,
// which is all a development run of the extension needs.

const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');

const here = __dirname;
fs.mkdirSync(path.join(here, 'server'), { recursive: true });
fs.copyFileSync(
  path.join(here, '..', 'nomos_legislation_mcp.py'),
  path.join(here, 'server', 'nomos_legislation_mcp.py'),
);
fs.copyFileSync(path.join(here, '..', '..', '..', 'LICENSE'), path.join(here, 'LICENSE'));

if (!process.argv.includes('--copy')) {
  // No dependencies to bundle, and no public repository to link to.
  execFileSync('npx', ['--yes', '@vscode/vsce@3', 'package', '--no-dependencies', '--allow-missing-repository'], {
    cwd: here,
    stdio: 'inherit',
    shell: process.platform === 'win32',
  });
}
