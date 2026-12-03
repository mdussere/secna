---
name: commit-prep
description: Prepare small, reviewable SECNA Git commit scripts with explicit file manifests, and run them only after the user's review and explicit go. Use when the user asks to prepare, review, or execute commits.
---

# Commit Prep

Prepare commits as explicit, reviewable changesets. This repository is **public**: other people read it, and Git history is permanent once pushed.

## Green-light rule

**Never run a commit script, `git commit` or `git push` until the user has reviewed the changes and explicitly authorised that commit.** Preparing and showing scripts is allowed; executing one is not implied by preparation, nor by a finished piece of work. There is no standing "commit when done" routine in this repository.

After an authorised commit is pushed, give the user GitHub links: `https://github.com/mdussere/secna/commit/<sha>` for commits and `https://github.com/mdussere/secna/blob/<branch>/<path>` for files.

Workline work happens on its branch (`workline/<name>`), not on `main`. Merging into `main` (which feeds the public site and the release) is the user's decision.

## Workflow

1. Inspect the full worktree with `git status --porcelain=v1 --untracked-files=all` and preserve unrelated changes.
2. Group files by one coherent intent. Keep plans and docs, skills, tooling and code in separate commits unless the user asks otherwise.
3. Write every commit manifest as an explicit file list. Never use a directory, glob, `git add .`, or `git add -A`.
4. Put each review-only commit script in the ignored root `commits/` directory. Before every commit block, abort if the index already contains staged changes. Stage each manifest with one literal `git add -- <file>` command per file, validate it with `git diff --cached --check`, and show the staged name-status and stat.
5. Run the **public repository check** (below) on the files of the manifest, and report the result with the script.
6. Write a concise 5–10-line commit message (see *Message style*).
7. Let the user inspect the script, the manifest and the files. After an explicit go, run only the named script, then `git fetch` and rebase or merge if the remote branch moved (never force-push), push, and report the result with the links.

## Public repository check

Before proposing a manifest, read every file in it for anything confidential:

- names of employers, colleagues, clients or internal projects, and their internal tools, configurations, traces, data or procedures;
- private repositories, private share links (such as ChatGPT share URLs) or private notes;
- secrets, tokens, `.env` files, personal identities beyond the speaker's public name.

If something is found, leave the file out of the manifest and tell the user. Also never commit virtual environments, caches, corpus data (`notebook/data/`), build outputs, downloaded model weights or private recordings.

## Readable script pattern

Use literal commands and a literal heredoc for each message. Avoid helper functions: repetition makes the exact staging operation easy to read.

```bash
# 01 — graph-to-vec foundation docs
git diff --cached --quiet || {
  echo "Abort: index already contains staged changes." >&2
  exit 1
}
git add -- "worklines/graph-to-vec/docs/0000_01_founding-discussion.md"
git add -- "worklines/graph-to-vec/docs/0000_02_ideas-summary.md"
git diff --cached --check
git diff --cached --stat
git diff --cached --name-status
git commit -F - <<'MESSAGE'
docs(graph-to-vec): record the workline's foundations

Keep the founding discussion, cleaned and translated.
Summarise the preparation notes the workline starts from.
No plan step is started by these docs.
MESSAGE
```

Keep the complete set of proposed commits together in one script when that makes review easier.

## Message style

- English, [Conventional Commits](https://www.conventionalcommits.org/): `type(scope): summary`, with a scope such as `notebook`, `presentation`, `voice`, `skills` or the workline name.
- 5–10 lines: the first line, a blank line, then 3–8 lines that explain the intent.
- If the commit materially changes a workline plan, include the `docs/LOGBOOK.md` entry or make the separation explicit.
- End with the attribution line the session's instructions require, if any.
