# Using Nómos from Claude

With the Nómos MCP server connected, Claude can search the Nómos legislation
library, list the EUROMOD parameters, read the research brief of one parameter
and, when you agree, submit the value it found for review under your name.

Claude does not decide anything. What it submits appears in the review
application as a proposal marked «External assistant», and a reviewer accepts or
rejects it there as usual.

## What you need

- **The address of the Nómos MCP server**, from the Nómos team. It looks like
  `https://<server>:8765/mcp`. On the development machine it is
  `http://127.0.0.1:8765/mcp`, started with `make mcp`.
- **Your own Nómos database login and password**: the ones you use in the review
  application. Everything Claude submits is recorded under that login, so do not
  share it and do not use a colleague's.
- **Claude Code** (the terminal program or its VS Code extension). The server is
  on the JRC network, so a client must reach it from your machine. Claude Code
  does. The connectors of claude.ai and of the Claude Desktop settings connect
  from Anthropic's servers on the internet and cannot reach it; for Claude
  Desktop see [the last section](#claude-desktop).

## Connect Claude Code

1. Add the server. In a terminal, replace `<server>` with the address you were
   given, and `login` and `password` with yours:

   ```bash
   claude mcp add --transport http --scope user nomos https://<server>:8765/mcp \
       --header "Authorization: Basic $(printf '%s' 'login:password' | base64)"
   ```

   The part after `Basic` is your login and password, base64-encoded. On the
   development machine the address is `http://127.0.0.1:8765/mcp` and the login
   is `jrc:jrc`.
   So just run:

```bash
claude mcp add --transport http --scope user nomos http://127.0.0.1:8765/mcp \
    --header "Authorization: Basic $(printf '%s' 'jrc:jrc' | base64)"
```
2. Start Claude Code and type `/mcp`. `nomos` must be listed as connected. Then
   ask: *"Check the Nómos connection."* Claude calls `connection_status` and
   reports your login, what it may do, and whether search by meaning is
   available.

The VS Code extension uses the same configuration: a server added in the
terminal is available there too.

To change the password, run `claude mcp remove nomos` and add it again.

### In a shared project file

A project can declare the server in `.mcp.json` without holding anybody's
password. The file refers to an environment variable that each person sets:

```json
{
  "mcpServers": {
    "nomos": {
      "type": "http",
      "url": "https://<server>:8765/mcp",
      "headers": { "Authorization": "Basic ${NOMOS_MCP_AUTH}" }
    }
  }
}
```

Set `NOMOS_MCP_AUTH` before starting Claude Code, for example in your shell
profile, to the base64 value of your login and password
(`printf '%s' 'login:password' | base64`). Never write the value itself in a file that is
committed.

## If it does not connect

| What you see | What it means |
| --- | --- |
| `/mcp` shows `nomos` as failed | The address is wrong, the server is down, or the header is missing. `curl https://<server>:8765/healthz` must answer `{"status": "ok", …}` |
| A tool answers «could not open a database session as '…': password authentication failed» | The login or password in the header is wrong. Encode it again (step 1) and add the server again |
| A tool answers «your database login may not do this» | Your login can search but is not a reviewer's. Ask the Nómos team for a login in the reviewer group |
| Search answers «no Nomergon worker is alive» | Search by meaning is off because the worker is stopped. Ask Claude to search with `mode="full_text"`, or tell the Nómos team |

## What to ask

**Find parameters worth researching.**

> List the French parameters for 2025 that Nómos could not find.

Claude calls `list_parameters(country="FR", year=2025, review="not_found")`.
Other filters: `provisional` (the text found is probably last year's),
`never_run`, `to_review`, or a word of the name or description
(*"the Irish parameters about jobseeker's benefit"*).

**Research one parameter.**

> Research `euromod://FR/bch00_fr/def_const/$bch00_age14plus_amt` for 2026.

or, as a command, with the parameter and the year:

```text
/mcp__nomos__research_parameter euromod://FR/bch00_fr/def_const/$bch00_age14plus_amt 2026
```

Claude gets the same brief as the review application's «Copy a prompt for an AI
assistant»: what the parameter is, the values EUROMOD has held, the date the
value is wanted for, what the Nómos pipeline tried and which texts it read, and
the official portals of the country. It then searches the Nómos library, and the
web if it has web access, and answers with the value, the source and a quote.

A bracket schedule (the income-tax barème) is researched as a whole. Its target
starts with `group:`, for example `group:FR:tinkt_fr:tin_schedule`;
`list_parameters` shows it under `schedules`.

**Search the law directly.**

> Search the Nómos library for the amount of the RSA in force on 1 July 2025.

Claude links each text it cites to its page on the official portal (Légifrance,
BOE, the Irish Statute Book, e-TAR, wetten.nl …), so you can check it in your
browser. A document that was uploaded as a file has no link. Some portals show
only the current text: compare the dates when the page and the quote differ.

**Submit what it found.**

> Submit it.

Claude calls `submit_finding`. Read its answer before you say this: check the
value, the dates and the quote. The answer of the tool tells you the item's id
and whether the value differs from the one EUROMOD holds. Then open the review
application: the proposal is in the Review tab, marked «External assistant» with
your login.

## What a submission must contain

- **A quote from a text of the Nómos library.** The server looks for the quote,
  word for word, in the passage Claude cites. If it is not there, the submission
  is refused and Claude is told which passage it resembles.
- **A text found only on the web cannot be cited.** It must be in the library
  first: see the next section.
- **Never a Country Report or OpenFisca.** They describe the model; they are not
  the law.

A submission is refused when the parameter and year were already reviewed, and
when EUROMOD holds the value from the national team.

A pending submission stays in the queue until a reviewer decides. Running the
Nómos pipeline again on that parameter does not replace it.

## Adding a text the library lacks

When Claude finds the value in a text that is not in the library, it shows you
the address and asks whether to add it. If you agree, it calls `add_source`:

> Add it to the library.

- **An act on an official portal** (Légifrance, BOE, eISB, e-TAR, wetten.nl,
  officielebekendmakingen.nl): the address is enough. The act is imported as
  legislation.
- **Any other document** (a circular, an instruction, a rate notice; a web page
  or a PDF): Claude also states its title, language, kind and the date it
  applies from. Check them. The document is always recorded as **guidance**: a
  proposal that quotes it shows that word to the reviewer.

The import takes from a few seconds to a few minutes. Claude then searches again
and can quote the text. Everything is recorded under your login, and the text
becomes visible to all analysts.

Three cases stay with you, in the review application under *Add sources*:

- a file on your computer;
- a law or a collective agreement that no official portal page gives (Claude may
  not declare a document to be legislation);
- a scanned PDF, which has no text: it needs a transcription.

## What the automatic checks do not cover

The Nómos pipeline has a second model that criticises each proposal. A
submission from Claude does not go through it. The server verifies that the
quote exists in the cited text, that the dates can belong to the year and that
the value is in the range of its unit. It does not verify that the quote really
sets this parameter. The reviewer does, and the review application says so on
the proposal.

## Claude Desktop

Claude Desktop cannot reach a server on the JRC network through its connector
settings. It can start the server itself on your machine, in the mode for one
person, if you have a checkout of the Nómos repository and
[uv](https://docs.astral.sh/uv/). In `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "nomos": {
      "command": "uv",
      "args": ["--directory", "/full/path/to/euromod/mcp-server", "run", "nomos-mcp"],
      "env": {
        "NOMOS_DATABASE_URL": "postgresql://<login>:<password>@<server>:5432/<database>"
      }
    }
  }
}
```

Here the login is in the database address, and it is again your own. Restart
Claude Desktop after editing the file.
