# Issue tracker: Local Markdown

Issues and specs for this repo live as markdown files in `.scratch/`.

## Conventions

- One feature per directory: `.scratch/<feature-slug>/`
- The spec is `.scratch/<feature-slug>/spec.md`
- Implementation issues are one file per ticket at `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01`, never a single combined tickets file
- Triage state is recorded as a `Status:` line near the top of each issue file (see `triage-labels.md` for the role strings)
- Comments and conversation history append to the bottom of the file under a `## Comments` heading

## When a skill says "publish to the issue tracker"

Create a new file under `.scratch/<feature-slug>/` (creating the directory if needed).

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. The user will normally pass the path or the issue number directly.

## Other conventions in use

- **Blocking**: a `Blocked by: NN, NN` line near the top. An issue is unblocked when every issue it lists is resolved.
- **Resolving**: append the answer under an `## Answer` heading and set the `Status:` line to `resolved`.
- **Reports**: a one-off analysis (a run review, a corpus survey) is a single `REPORT.md` or `README.md` in its own dated folder, with its data files beside it. Open items it leaves go into issue files, not into the report.
- **Finished folders are deleted**, once their decisions are in an ADR, a README or CLAUDE.md. Git history keeps them. [docs/roadmap.md](../roadmap.md) §7 lists the folders still open.
