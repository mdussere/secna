# AGENTS.md

Instructions for every coding agent working in this repository (Claude Code, Codex or another client). `CLAUDE.md` only points here.

## Project orientation

**SECNA** (*Summarise · Embed · Cluster · Name · Aggregate*) is a talk given at the Generative AI Bordeaux meetup (#7, 19 November 2026), *"Your corpora keep growing. Your token budget doesn't."*, and everything public around it: the presentation, the notebook, the sources. Data science finds the structure, the LLM gives it meaning, so the bill follows the number of clusters, not the number of documents. Start with [README.md](README.md).

The talk's material is **published** (GitHub Pages, Colab, Codespaces) and stays as it ran: `presentation/`, `notebook/secna.ipynb`, `voice/`. New work happens in **worklines**, on their own branch.

## Language

English everywhere: code, docs, plans, notes, commit messages. The user (Michaël) often writes or dictates in French; keep his meaning, and answer him in the language he uses.

## Public repository

This repository is **public** (github.com/mdussere/secna), and Git history is permanent once pushed.

- Never write the names of the user's employers, colleagues, clients or internal projects, nor their internal tools, configurations, traces, data or procedures.
- No private repositories, private share links (such as ChatGPT share URLs) or private notes.
- Public sources and public corpora only. No secrets, tokens or `.env` files.
- The speaker's identification line (cover, abstract) is the only affiliation mention allowed.
- If unsure whether something is confidential, leave it out and ask.

## Mandatory skill

**`workline`** (`skills/workline/SKILL.md`): read it before creating or changing a plan, a workline or any tracked multi-step effort. It defines the workline layout, the plan template, the green-light protocol, doc naming and the logbook.

Other skills, used when the task calls for them:

- `commit-prep`: prepare commits as review scripts. **Nothing is committed or pushed until the user has reviewed the changes and said go.**
- `shared-chat-discussion`: capture a shared ChatGPT discussion into a workline.
- `clean-verbatim`: clean up a dictated monologue or a captured discussion.

Skills live in `skills/<name>/` and are linked from `.claude/skills/` (Claude Code) and `.agents/skills/` (Codex). Add a new skill the same way, with both links.

## Workline protocol

1. Identify the relevant workline under `worklines/<name>/`.
2. Read `plan_<name>.md` completely before changing that workline or starting its work.
3. Respect the plan's non-goals, dependencies and acceptance criteria.
4. Planning and documentation are allowed by default. Do not implement a plan step until the user says **`🟩 go Step N`**.
5. If the scope changes materially, update the plan first and add a dated entry to `docs/LOGBOOK.md`.
6. Put workline evidence and decisions in `worklines/<name>/docs/`, linked from the plan. A workline folder holds only its plan and its docs.

Active worklines:

| Workline | Branch | Read first | Boundary |
| --- | --- | --- | --- |
| `graph-to-vec` | `workline/graph-to-vec` | `worklines/graph-to-vec/plan_graph-to-vec.md` | Turn an activity graph of SECNA's pull requests into coordinates through a physical simulation, render them in 3D, and evaluate semantic, graph and composed vectors on known signals. Ends, later, in a short notebook and a presentation. |

## Tests and tooling

- **All code is pytest**, in `tests/`, one subfolder per workline or subject, named after it (`tests/graph-to-vec/`, `tests/secna/`). A workline never writes tests outside its own folder.
- **Progress through tests**: each advance is a test that states and checks it. Once something is settled, the next stage starts in a new test file; settled files are not reworked. *Training tests* learn and compare libraries, progressively: start from the simplest tool, move on only when a limitation shows.
- File naming: `test_<step><substep>_<name>.py`, with the plan's numbering.
- Environment with **uv**: `uv sync`, then `uv run pytest …`. Dependencies are grouped in `pyproject.toml` (`dev`, `secna`, `embed`, one group per workline, `scrape`); `uv.lock` is committed. `notebook/requirements.txt` stays for the published notebook (pip, Colab, Codespaces).
- A bare `uv run pytest` runs the workline tests. The SECNA cells are run by naming their file, one file per call (`uv run pytest -s tests/secna/test_secna_langchain.py`).
- Mark tests that need the network, a key or a browser with `@pytest.mark.live` or `@pytest.mark.integration`.
- Data and outputs stay out of Git (`tests/*/data/`). Do not claim that something works without running it; report the command and its result in the logbook.
