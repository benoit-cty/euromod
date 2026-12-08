'use strict';
// Runs inside a real VS Code (how: see "Working on the extension" in README.md).
// It checks that the extension activates, offers one MCP server without its
// connection string, hands the string over only at start, and that the command
// it gives VS Code is a server that answers. NOMOS_TEST_DATABASE_URL must name a
// database the server can read.

const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const vscode = require('vscode');

const TOOLS = ['corpus_overview', 'find_acts', 'get_legislation_chunk', 'read_provision', 'search_legislation'];

/** Starts the server the way VS Code would and asks it for its tools. */
function listTools(server) {
  return new Promise((resolve, reject) => {
    const child = spawn(server.command, server.args, { env: { ...process.env, ...server.env } });
    const timer = setTimeout(() => finish(new Error(`no answer from the server. stderr: ${stderr}`)), 120_000);
    let buffer = '';
    let stderr = '';
    function finish(error, names) {
      clearTimeout(timer);
      child.kill();
      if (error) reject(error);
      else resolve(names);
    }
    const send = (message) => child.stdin.write(`${JSON.stringify({ jsonrpc: '2.0', ...message })}\n`);
    child.on('error', finish);
    child.stderr.on('data', (chunk) => (stderr += chunk));
    child.stdout.on('data', (chunk) => {
      buffer += chunk;
      let end;
      while ((end = buffer.indexOf('\n')) >= 0) {
        const message = JSON.parse(buffer.slice(0, end));
        buffer = buffer.slice(end + 1);
        if (message.id === 1) {
          send({ method: 'notifications/initialized' });
          send({ id: 2, method: 'tools/list' });
        } else if (message.id === 2) {
          finish(undefined, message.result.tools.map((tool) => tool.name).sort());
        }
      }
    });
    send({
      id: 1,
      method: 'initialize',
      params: { protocolVersion: '2025-03-26', capabilities: {}, clientInfo: { name: 'in-vscode-test', version: '0' } },
    });
  });
}

exports.run = async function run() {
  const url = process.env.NOMOS_TEST_DATABASE_URL;
  assert.ok(url, 'set NOMOS_TEST_DATABASE_URL');

  const extension = vscode.extensions.getExtension('jrc-nomos.nomos-legislation');
  assert.ok(extension, 'the extension is not loaded');
  const { provider } = await extension.activate();
  console.log('activated; VS Code accepted the MCP server provider');

  const commands = await vscode.commands.getCommands(true);
  for (const id of ['setConnection', 'forgetConnection', 'check']) {
    assert.ok(commands.includes(`nomosLegislation.${id}`), `command ${id} is missing`);
  }

  const [listed] = await provider.provideMcpServerDefinitions();
  assert.ok(listed instanceof vscode.McpStdioServerDefinition);
  assert.equal(listed.label, 'Nómos legislation');
  assert.deepEqual(listed.env, {}, 'the listed server must not carry the connection string');
  console.log(`listed: ${listed.command} ${listed.args.join(' ')}`);

  // Nothing stored and the prompt cancelled: the server is not started.
  await vscode.commands.executeCommand('nomosLegislation.forgetConnection');
  vscode.window.showInputBox = async () => undefined;
  assert.equal(await provider.resolveMcpServerDefinition(listed), undefined);

  // Typed at the prompt: stored, and from then on handed over without asking.
  let asked = 0;
  vscode.window.showInputBox = async (options) => {
    asked += 1;
    assert.equal(options.password, true, 'the prompt must hide what is typed');
    assert.ok(options.validateInput('not a connection string'));
    assert.equal(options.validateInput(url), undefined);
    return url;
  };
  const resolved = await provider.resolveMcpServerDefinition(listed);
  assert.equal(resolved.env.NOMOS_DATABASE_URL, url);
  await provider.resolveMcpServerDefinition(listed);
  assert.equal(asked, 1, 'a stored connection string must not be asked for again');
  console.log('connection string stored in secret storage and handed over at start only');

  assert.deepEqual(await listTools(resolved), TOOLS);
  console.log(`the server started by that command answers with its ${TOOLS.length} tools`);

  // The Check Setup command, with the dialog it would show captured.
  let shown;
  vscode.window.showInformationMessage = async (message, options) => {
    shown = { message, detail: options?.detail };
  };
  vscode.window.showErrorMessage = async (message, options) => {
    shown = { message, detail: options?.detail };
  };
  await vscode.commands.executeCommand('nomosLegislation.check');
  assert.equal(shown.message, 'Nómos legislation: the setup works.', shown.detail);
  assert.match(shown.detail, /^Connected to database /);
  console.log(`Check Setup says: ${shown.detail.split('\n')[0]}`);

  await vscode.commands.executeCommand('nomosLegislation.forgetConnection');
};
