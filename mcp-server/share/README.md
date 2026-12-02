# Nómos legislation search for your AI assistant

One file, `nomos_legislation_mcp.py`, that lets an AI assistant (Claude, VS Code Copilot, or any other MCP client) search and read the Nómos legislation database: fiscal and social legislation of France, Spain (with its regions), Ireland, Lithuania and the Netherlands, with dated versions of each provision.

It only reads. It cannot change anything in the database.

## What you need

- **Network access to the Nómos database server** from your machine (the JRC network or a VDI).
- **The connection string**, which the Nómos team sends you separately. It looks like `postgresql://<login>:<password>@<server>:5432/<database>`. Treat it like a password: do not put it in a shared file or a repository.
- **[uv](https://docs.astral.sh/uv/)**, the program that runs the server. On Windows, `install.ps1` installs it for you when it is missing; otherwise install it yourself. The first start downloads two small Python packages; behind the corporate proxy, `HTTPS_PROXY` must be set as for any other download.

No model is installed on your machine. The search by meaning is computed on the Nómos team's server.

## Set it up

Pick the route for your assistant.

### VS Code: the extension

Install `nomos-legislation-0.1.0.vsix` (Extensions view, `…` menu, *Install from VSIX…*), then run the command **Nómos Legislation: Set Database Connection String** and paste the connection string. The extension contains the server, and its page in VS Code has the full instructions.

### Claude Code and OpenCode: the install script

Keep the script in the same folder as `nomos_legislation_mcp.py` and run it in a terminal.

Linux and macOS:

```bash
./install.sh
```

Windows:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1
```

The script:

- copies the server into your user folder;
- asks once for the connection string and keeps it in one file there, so no assistant's configuration holds the password;
- tests the connection and says what it found;
- registers the server in Claude Code and in OpenCode, whichever are installed, for all your projects.

Run it again to change the connection string or to install a newer version of the server. `./install.sh claude` (or `-Client claude`) sets up one assistant only. `./install.sh --uninstall` (or `-Uninstall`) removes everything except the OpenCode entry, which you delete from its `opencode.json` by hand.

### Any other assistant, or by hand

Save `nomos_legislation_mcp.py` somewhere permanent, then register it in your assistant. Replace the path and the connection string.

**Claude Desktop** (`claude_desktop_config.json`) and most other clients:

```json
{
  "mcpServers": {
    "nomos-legislation": {
      "command": "uv",
      "args": ["run", "/full/path/to/nomos_legislation_mcp.py"],
      "env": {
        "NOMOS_DATABASE_URL": "postgresql://<login>:<password>@<server>:5432/<database>"
      }
    }
  }
}
```

**Claude Code:**

```bash
claude mcp add nomos-legislation \
  --env NOMOS_DATABASE_URL='postgresql://<login>:<password>@<server>:5432/<database>' \
  -- uv run /full/path/to/nomos_legislation_mcp.py
```

**VS Code** (`.vscode/mcp.json`):

```json
{
  "servers": {
    "nomos-legislation": {
      "type": "stdio",
      "command": "uv",
      "args": ["run", "/full/path/to/nomos_legislation_mcp.py"],
      "env": {
        "NOMOS_DATABASE_URL": "postgresql://<login>:<password>@<server>:5432/<database>"
      }
    }
  }
}
```

**Without uv:** run `pip install "mcp>=1.2,<2" "psycopg[binary]>=3.1"` once, then use `python` as the command and the file's path as its only argument.

To test the connection outside any assistant, run `uv run nomos_legislation_mcp.py --check` with `NOMOS_DATABASE_URL` set.

### Check it works

Ask your assistant: *"Use the Nómos tools to tell me what the legislation corpus covers."*

## What the assistant can do with it

| Tool | What it does |
|---|---|
| `search_legislation` | Finds passages by meaning and by keywords. Filters: country or region, a date (`as_of`), languages. |
| `read_provision` | Returns the whole article or section behind a search result, in the version in force on a date you give, and lists the versions held. |
| `get_legislation_chunk` | Returns one passage exactly as stored, to check a quotation. |
| `find_acts` | Lists the acts held, by part of a title or number, to check whether a law is covered. |
| `corpus_overview` | Shows what is held per country and whether search by meaning is available right now. |

Questions that work well:

- *"What was the Irish National Training Fund levy rate on 1 July 2025? Quote the provision."*
- *"Find the Navarra income tax schedule in force in 2025 and show me how the article changed over time."*
- *"Is Spain's Ley 35/2006 in the corpus, and which versions of article 63?"*

## Good to know

- **The corpus is a selection,** built for tax-benefit modelling. An act that is not found may simply not be held. Ask the assistant to check with `find_acts` before concluding that a rule does not exist.
- **Texts are in the original language.** Some also have an English machine translation, and each result says which it is. You can ask in English either way.
- **Dates matter.** Give a date ("in force on 1 July 2025") whenever you can; without one, old versions are searched too.
- **Most provisions are held in their current version only.** Older versions exist for some; Lithuania has full history from 2022.
- **Search by meaning depends on the Nómos team's server.** When it is off, the search falls back to keywords and the result carries a warning.
- **Your search text is stored** in the database's job table, where the Nómos team can read it. Do not put anything confidential in a query.

## If something goes wrong

| Message | What to do |
|---|---|
| `NOMOS_DATABASE_URL is not set` | Set up by script: run the script again. Set up by hand: the `env` block is missing from your configuration, or the assistant was not restarted after you added it. |
| `uv is not installed` / `uv could not be installed` | Install [uv](https://docs.astral.sh/uv/getting-started/installation/) by hand, open a new terminal and run the script again. On Windows the automatic install needs internet access through the proxy. |
| `Could not connect to the Nómos database` | Check that you are on the JRC network and that the connection string was copied in full. |
| `permission denied` | The login was not given the search role. Tell the Nómos team. |
| A warning about "keyword-only search" | The Nómos server is not running. Results are still valid, but use the law's own words in the law's language. |
