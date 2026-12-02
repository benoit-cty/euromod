'use strict';
// Nómos legislation search for VS Code: offers the bundled MCP server to the
// editor's AI assistant and keeps the database connection string in VS Code's
// secret storage. The server itself is server/nomos_legislation_mcp.py, run with uv.

const { execFile } = require('node:child_process');
const path = require('node:path');
const vscode = require('vscode');
const { UV_DOCS, findUv, looksLikeConnectionString, proxyEnv, serverCommand } = require('./launch');

const PROVIDER_ID = 'nomos-legislation'; // as declared under mcpServerDefinitionProviders in package.json
const LABEL = 'Nómos legislation';
const SECRET_KEY = 'databaseUrl';

function currentUv() {
  return findUv(vscode.workspace.getConfiguration('nomosLegislation').get('uvPath'));
}

function currentProxy() {
  return proxyEnv(vscode.workspace.getConfiguration('http').get('proxy'));
}

/**
 * Asks for the connection string and stores it. Undefined when the person cancels.
 * @param {vscode.ExtensionContext} context
 */
async function askForConnection(context) {
  const typed = await vscode.window.showInputBox({
    title: 'Nómos legislation: database connection string',
    prompt:
      'Paste the connection string the Nómos team sent you. It is kept in VS Code’s secret storage, not in your settings.',
    placeHolder: 'postgresql://<login>:<password>@<server>:5432/<database>',
    password: true,
    ignoreFocusOut: true,
    validateInput: (value) => (looksLikeConnectionString(value) ? undefined : 'It must start with postgresql://'),
  });
  const url = typed?.trim();
  if (!url) return undefined;
  await context.secrets.store(SECRET_KEY, url);
  return url;
}

async function reportMissingUv() {
  const how = 'How to Install uv';
  const choice = await vscode.window.showErrorMessage(
    'Nómos legislation needs the program “uv” to run its server, and did not find it. ' +
      'Install uv, then restart VS Code. If it is installed in an unusual folder, set “nomosLegislation.uvPath”.',
    how,
  );
  if (choice === how) await vscode.env.openExternal(vscode.Uri.parse(UV_DOCS));
}

/**
 * @param {string} command
 * @param {string[]} args
 * @param {NodeJS.ProcessEnv} env
 * @returns {Promise<{ ok: boolean, text: string }>}
 */
function run(command, args, env) {
  return new Promise((resolve) => {
    execFile(command, args, { env, timeout: 180_000, windowsHide: true }, (error, stdout, stderr) => {
      const text = stdout.trim() || stderr.trim() || (error ? error.message : '');
      resolve({ ok: !error, text: text.slice(-2000) });
    });
  });
}

/**
 * The “Check Setup” command: runs the server's own --check and shows what it says.
 * @param {vscode.ExtensionContext} context
 * @param {string} serverFile
 */
async function checkSetup(context, serverFile) {
  const uv = currentUv();
  if (!uv) return reportMissingUv();
  const url = (await context.secrets.get(SECRET_KEY)) ?? (await askForConnection(context));
  if (!url) return undefined;
  const { command, args } = serverCommand(uv, serverFile, { check: true });
  const result = await vscode.window.withProgress(
    {
      location: vscode.ProgressLocation.Notification,
      title: 'Nómos legislation: testing the connection. The first run downloads a few small Python packages.',
    },
    () => run(command, args, { ...process.env, ...currentProxy(), NOMOS_DATABASE_URL: url }),
  );
  if (result.ok) {
    await vscode.window.showInformationMessage('Nómos legislation: the setup works.', {
      modal: true,
      detail: result.text,
    });
  } else {
    await vscode.window.showErrorMessage('Nómos legislation: the check failed.', { modal: true, detail: result.text });
  }
  return undefined;
}

/**
 * Once, after installation: say what is left to do.
 * @param {vscode.ExtensionContext} context
 */
async function welcome(context) {
  if (context.globalState.get('welcomed') || (await context.secrets.get(SECRET_KEY))) return;
  await context.globalState.update('welcomed', true);
  const set = 'Set Connection String';
  const choice = await vscode.window.showInformationMessage(
    'Nómos legislation search is installed. To finish, paste the connection string the Nómos team sent you.',
    set,
  );
  if (choice === set) await vscode.commands.executeCommand('nomosLegislation.setConnection');
}

/** @param {vscode.ExtensionContext} context */
function activate(context) {
  const serverFile = path.join(context.extensionPath, 'server', 'nomos_legislation_mcp.py');
  const version = context.extension.packageJSON.version;
  /** @type {vscode.EventEmitter<void>} */
  const changed = new vscode.EventEmitter();

  /** @type {vscode.McpServerDefinitionProvider<vscode.McpStdioServerDefinition>} */
  const provider = {
    onDidChangeMcpServerDefinitions: changed.event,

    // VS Code calls this eagerly, with nobody to answer a prompt: the server is
    // listed without its connection string.
    provideMcpServerDefinitions() {
      const { command, args } = serverCommand(currentUv() ?? 'uv', serverFile);
      return [new vscode.McpStdioServerDefinition(LABEL, command, args, {}, version)];
    },

    // Called when the server is about to start: the moment to ask for the
    // connection string, and the only place it is handed over.
    async resolveMcpServerDefinition(server) {
      const uv = currentUv();
      if (!uv) {
        void reportMissingUv();
        return undefined;
      }
      const url = (await context.secrets.get(SECRET_KEY)) ?? (await askForConnection(context));
      if (!url) return undefined;
      const { command, args } = serverCommand(uv, serverFile);
      server.command = command;
      server.args = args;
      server.env = { ...currentProxy(), NOMOS_DATABASE_URL: url };
      return server;
    },
  };

  context.subscriptions.push(
    changed,
    vscode.lm.registerMcpServerDefinitionProvider(PROVIDER_ID, provider),
    vscode.commands.registerCommand('nomosLegislation.setConnection', async () => {
      if (!(await askForConnection(context))) return;
      changed.fire();
      void vscode.window.showInformationMessage(
        'Nómos legislation: connection string saved. A server that is already running uses it after a restart ' +
          '(command “MCP: List Servers”).',
      );
    }),
    vscode.commands.registerCommand('nomosLegislation.forgetConnection', async () => {
      await context.secrets.delete(SECRET_KEY);
      changed.fire();
      void vscode.window.showInformationMessage('Nómos legislation: connection string forgotten.');
    }),
    vscode.commands.registerCommand('nomosLegislation.check', () => checkSetup(context, serverFile)),
    vscode.workspace.onDidChangeConfiguration((event) => {
      if (event.affectsConfiguration('nomosLegislation.uvPath')) changed.fire();
    }),
  );

  // The tests drive the provider directly. Outside the test runner nothing is
  // exported, so no other extension can ask this one for the connection string.
  if (context.extensionMode === vscode.ExtensionMode.Test) return { provider };
  void welcome(context);
  return undefined;
}

module.exports = { activate };
