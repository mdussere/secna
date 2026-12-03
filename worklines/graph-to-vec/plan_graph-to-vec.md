---
**Status**: 📋 Draft
**Date**: 2026-12-02
**Priority**: Medium
**Maintained**: Yes
---

# Graph-to-Vec — from an activity graph to coordinates (workline `graph-to-vec`)

## Overview

SECNA gives each pull request a place on a map through its *text*. Graph-to-Vec gives the same corpus a second map through its *activity*. It builds a graph of who contributes what, where, with whom, and lets a numerical simulation place every node: particles repel each other, relations pull related ones back, and intrinsic node properties drawn from activity history change the balance. The equilibrium coordinates, and the trajectory that leads to them, form a geometry that is independent of textual semantics. A separate web viewer shows them in 3D, in the spirit of the deck's constellation.

The work then evaluates **three representations of the same pull requests**:
- the **semantic vector**: SECNA's embedding;
- the **graph vector**: the coordinates from the physical simulation;
- their **normed composition**.

The test is whether each one can find a known signal, and find it consistently.

The corpus is SECNA's own public one: the pull requests of the `langchain-ai` GitHub organisation. The work starts on the three months the notebook uses, and extends to one year once the pipeline holds. Nothing non-public enters the workline.

The work is **exploratory for a good while**. It starts with a plain first look, a 3D projection of a simple PR graph. It then ramps up progressively, from the simplest tool to the next one when a limitation shows, then builds its own pieces, all as **progressive pytest tests**. The final form, much later, will be **another notebook and another presentation**. This plan does not detail that part.

**Guiding constraint, at every step (Michaël, 2026-12-02): the final notebook stays short, well under 200 lines, ideally closer to 80.** The tests can be as thorough as they need to be, but the result must be simple to set up and demonstrable in a few lines. Every choice is also judged by how much of the final notebook it costs: fewer dependencies, fewer moving parts, the simplest method that shows the effect.

**Done means** (for this plan):
- a first 3D picture of a PR graph, with what it teaches about links;
- a ramp-up log closed by two technology choices (graph store, rendering);
- an approved graph schema;
- a reproducible pipeline from extraction to graph;
- a standalone simulation that exports coordinates under a documented contract;
- an experiment report on the effects of node properties and edge weights;
- a viewer that only reads that contract;
- a tripartite evaluation (semantic, graph, composition) on known signals, with its limits.

Everything is driven and checked by tests under `tests/`.

## Workline directory layout

- Plan (this file): `worklines/graph-to-vec/plan_graph-to-vec.md`
- Produced docs: `worklines/graph-to-vec/docs/`
- Code, as pytest tests: `tests/graph-to-vec/`, the workline's own folder (see *Test strategy*)
- The SECNA notebook's pytest version, moved out of `notebook/`: `tests/secna/`
- Data and run outputs: local only, gitignored

## Test strategy (Michaël, 2026-12-02)

- **All code is pytest.** It lives in `tests/`, isolated in **one subfolder per workline or subject**, named after it: `tests/graph-to-vec/` for this workline, and `tests/secna/` for the SECNA notebook's pytest version. A workline never writes tests outside its own folder.
- **Progress is made through tests.** Each step adds tests that state what is expected and check it. Once something is settled, it stays as it is, and the next stage starts in a **new test file**: settled files are not reworked.
- **Training tests** (*formation*) learn a library or a method: use it, check it does what we think, compare it with its alternatives, and record what it brings and what it does not.
- **File naming** (Michaël, 2026-12-02): `test_<step><substep>_<name>.py`, using the same numbering as the docs, inside the workline's folder. For example, `tests/graph-to-vec/test_0202_formation_networkx.py` and `tests/graph-to-vec/test_0401_extract.py`. Files then sort in the order of the plan.
- Data and outputs that tests produce stay out of Git. Tests that need the network, a key or a browser are marked `live` or `integration` and are left out of the default run.

## Environment (as in tanstaafllm, in place since 0.6)

- **uv** manages the development environment from a root `pyproject.toml` (`[tool.uv] package = false`: the repository is not an installable package), with a committed `uv.lock` and a `.python-version` set to 3.12 (the version of the Codespaces image).
- **Dependency groups**:
  - `dev`: pytest and the shared test tools;
  - `secna`: what `tests/secna/` needs, the packages of `notebook/requirements.txt` except the local embedding model;
  - `embed`: `sentence-transformers` and torch (CPU wheel), **not installed by default** (`uv sync --group embed`): by default it pulled the CUDA build, a 5.9 GB environment for nothing;
  - `graph-to-vec`: filled one library at a time, as the tests need them;
  - `scrape`: Playwright, for the `shared-chat-discussion` skill.
- Run with `uv sync`, then `uv run pytest tests/graph-to-vec` (default run: `-m "not live and not integration"`).
- A root `pytest.ini` declares the `live` and `integration` markers. A bare `uv run pytest` runs `tests/graph-to-vec/`. The SECNA cells are run by naming their file, one file per call, because `test_secna_langchain.py` re-imports `test_secna.py`'s cells.
- `notebook/requirements.txt` stays as it is: Colab, Codespaces and the README's instructions for the published notebook still use pip.
- The local root `.venv` (Python 3.14, empty) was replaced by uv's (Python 3.12, 570 MB).

## Goals ✅

- **A final result that fits in a short notebook** (well under 200 lines): every step keeps in mind what of its work will survive there, and prefers the simplest option that demonstrates the point.
- A **first look**: a simple PR graph from the three-month corpus, a first physical simulation, a 3D picture. It shows what the representation gives before any exploitation, and starts answering *what makes a good link* for the simulation.
- A **progressive ramp-up**, as training tests: start from the simplest tool, push it until a limitation shows, then take the next simplest option. It is closed by **two technology choices**, the persisted graph store and the visual rendering, which carry through to the final notebook and presentation. The SECNA deck's own particle engine is the first candidate for the rendering.
- A **graph schema intent**: what enters the graph and why. It covers typed relations, stable identifiers, timestamps, intrinsic node properties kept apart from edge weights, bots and missing data, and extraction costs.
- A **reproducible extraction and graph pipeline**, validated on three months, then on one year.
- A **standalone numerical simulation**: node-borne repulsion, tension along relations, configurable node and link properties, inertial mass treated separately. Dimension *d* is a parameter.
- A **coordinate and metadata contract**: stable node IDs, coordinates, *d*, parameters, seed, and optional snapshots. It is the only link between simulation and rendering.
- **Experiments** from a uniform baseline: convergence, sensitivity, repeatability, cost and neighbourhood quality, first on small real subsets and then on the full corpus.
- An **independent web 3D viewer** that reads the contract, with optional replay of the simulation's snapshots and a clearly labelled projection when *d* > 3.
- A **tripartite evaluation** on objective criteria: semantic vector, graph vector, and their normed composition, judged on how well and how consistently each one isolates **known signals**, starting with the three months of LangChain pull requests.

## Non-goals ❌

- No graph database server or external service. An embedded, file-based store, chosen in Step 2, is allowed.
- The viewer computes no layout and no forces. Any animation only replays exported snapshots.
- No text semantics inside the graph or the simulation: the graph vector stays independent of the semantic one, so that the two, and their composition, can be compared.
- **No study of the temporal component** (time slices, temporal distances): it would take the work too far. Timestamps are kept in the graph, but time is not a dimension of the vectors here.
- No "SECNA++" multi-view maps or agentic navigation. The only composition in scope is the normed composition of the semantic and graph vectors, used in the evaluation.
- No LLM calls in the graph, the simulation or the viewer.
- The demo does not present the validation. As SECNA did, the final notebook illustrates that the clustering works and gives something; the objective validation lives in the tests and the evaluation report.
- The final notebook and presentation are not built in this plan. They are a later step.
- The published talk material keeps its behaviour: the deck, `notebook/secna.ipynb` and the voice. Moving the pytest version of the notebook (0.6) changes paths and instructions, not results.
- No non-public data: no enterprise document stores, no private activity logs.
- No ranking or profiling of individual contributors in the report or the viewer, even though GitHub logins are public.

## Key decisions / assumptions

- 2026-11-30, Michaël: start from SECNA's real corpus rather than a synthetic one, and extend from three months to one year. ([0000_01](docs/0000_01_founding-discussion.md) § 9–10)
- 2026-11-30, Michaël: initial entities are pull requests, contributors and repositories; branches maybe; files probably not at first. Scope is decided incrementally. (original intent § 2)
- 2026-11-30, Michaël: weighting is first about **intrinsic node properties**, not only edge weights. Repulsion is borne by the nodes, and attraction is a tension along relations. The interest is the **dynamics**. (0000_01 § 5)
- 2026-11-30, Michaël: **activity is not authority**. Activity properties are kept separate, never merged into one score. (original intent § 2, 0000_01 § 6)
- 2026-11-30, Michaël: the simulation and the renderer are independent components, connected only by the coordinate contract. (original intent, 0000_01 § 12)
- 2026-11-30, Michaël: no technology selection before the step that needs it. (0000_01 § 12)
- 2026-12-02, Michaël: **all code is progressive pytest** in `tests/`, with training tests to learn and compare libraries. The SECNA tests move out of `notebook/` into `tests/secna/`.
- 2026-12-02, Michaël: the one-year window is **2025-10-23 → 2026-10-23** (end exclusive); it contains the notebook's three months (2026-07-23 → 2026-10-23).
- 2026-12-02, Michaël: the ramp-up is **progressive**, not a survey. Start with the simplest tool, see its limitations, and move to the next option only when one matters. Each move is a new test file.
- 2026-12-02, Michaël: the final output, much later, is another notebook and another presentation. The notebook must stay **well under 200 lines** (ideally ~80): simple to set up, demonstrable in a few lines, whatever the depth of the tests behind it.
- 2026-12-02, Michaël: the ramp-up includes unit tests on the graph library, and it closes with technology choices. The graph is **persisted** in a real, embedded store so that it is not rebuilt at every run. Rendering matters because the work ends in a presentation. The deck's existing pseudo-physics rendering is studied as a reuse candidate.
- 2026-12-02, Michaël: **start with a first look** (Step 1). Take the small corpus, build a simple graph from the **existing extraction** (authors, repositories and the metadata already fetched, no extra API call), run a first physical simulation into 3D, and see what it gives, visually first, before any clustering. It is also how we start judging whether a link is a good one for the simulation.
- 2026-12-02, Michaël: the evaluation is **tripartite**: semantic vector (SECNA's embedding), graph vector (the physical projection), and the normed composition of the two. It rests on **objective** criteria. The main one is isolating a **known signal** and finding it again consistently across runs. Cluster quality and density are secondary, because dense does not mean meaningful. The evaluation starts on the **three months** of LangChain PRs.
- 2026-12-02, Michaël: the temporal component is left out for now.
- Assumption: one year is roughly 4 × the 14,947 PRs of three months (~60k PRs), with a few thousand contributors and ~150 repositories. Step 4 measures it.

## Open questions (to settle within the step that needs them)

- **Q2 — Extraction scope v1** (Step 3): head branch and fork (cheap fields of the same query)? Reviewer identities (one extra connection per PR)? Changed files (heavier, risk of HTTP 502)? Step 1 gives a first measure of the cost of files.
- **Q6 — First-look links** (Step 1), partly settled: no extra extraction (Michaël, 2026-12-02). Open: PR–author and PR–repository first, then adding PR–label? Branch target? Cross-references parsed from descriptions (`#1234`), which are structural but read the text?
- **Q8 — Corpus baseline** (now): the talk's 14,947 PRs can no longer be fetched (12,370 today). Is there a copy of the original cache? Otherwise, today's corpus becomes the baseline, and S and E are re-run on it before Step 8.
- **Q9 — Path words** (Step 3): words of the file paths a PR touches (`trace`, `messages`, `runtime`, `subagent`…) link 78 % of the PRs across repositories, the only property about *what* a PR changes (people link 84 %, but say *who*). They are topical: does that break the non-goal "no text semantics in the graph", or are paths structure? Decide before adding them (0113_01).
- **Q7 — Known signals** (Step 8): which signals, fixed before looking at the results? See 8.2 for candidates.

## Risks / constraints

- **Public repository**: everything committed is public and permanent. Commits only after the user's review (`commit-prep`), with the public-repository check.
- **Moving the SECNA tests** breaks paths if done halfway:
  - `DATA` in `test_secna.py`;
  - the `.env` path in `conftest.py`;
  - `from test_secna import *` in `test_secna_langchain.py`;
  - the README, `presentation/tools/build_cells.py` and `presentation/nb_display.py`.

  Mitigation: move them in one sub-step, then check by running the offline tests and rebuilding the cells.
- **GitHub API cost**: per-PR connections (reviews, files) multiply calls and time-outs. Mitigation: measure on one repository and one month before any full run; cache raw responses per day, like `fetch_corpus.py`.
- **Hubs and bots**: very active accounts, bots, huge repositories and files touched by everything (lock files, changelogs) can dominate the geometry. Mitigation: explicit handling in the schema, and normalisation as an experimental factor; Step 1 shows the problem early.
- **O(N²) repulsion**: naive repulsion does not scale to ~60k+ nodes. Mitigation: small subsets first, then an approximation chosen and measured in Steps 5 and 6.
- **Randomness and local minima**: compare distances, neighbourhoods and clusters across seeds, aligned (Procrustes), never raw coordinates.
- **Label leakage and biased signals**: a signal that the graph states directly (a PR's repository, a bot author) is trivially recovered by the graph vector. A signal discovered by SECNA's semantic map favours the semantic vector. Mitigation: each known signal is defined by a rule, fixed before the results, with its expected bias written down; at least one signal is independent of both the graph's edges and SECNA's clusters.
- **Composition imbalance**: the semantic vector has hundreds of dimensions, the graph vector a few. Mitigation: each block is normalised before composing, and the weight of each block is an explicit parameter.
- **Complexity creep**: richer tests and experiments pull towards machinery the final notebook cannot carry. Mitigation: every step's synthesis states what it would add to the final notebook (lines, dependencies), and the technology choices (2.6, 2.7) weigh that cost explicitly.
- **Premature lock-in**: the simplest tool may hide a limit that only shows at scale. Mitigation: each tool is pushed to the scale of the next step (three months, then one year) before a decision, and every limitation goes into the ramp-up log.
- **Reproducibility without committed data**: runs are reproducible from tests, dates and parameters; the data is re-fetched.

## 🚦 Green light protocol

- Default: planning and docs only until the user explicitly says **"🟩 go Step N"** (or a sub-step).
- If the scope changes materially, update this plan before proceeding.
- Nothing is committed or pushed without the user's review (skill `commit-prep`).

## Plan steps (no execution until green light)

### Step 0 — Foundations
**Status**: 🧪 In progress
- [x] 0.1 Intent written by Michaël (commits `242401b`, `8ee11d3`); its content is folded into this plan, and the separate `INTENT.md` is removed (it stays in Git history).
- [x] 0.2 Founding discussion captured, cleaned, translated and stripped of non-public details: [0000_01_founding-discussion.md](docs/0000_01_founding-discussion.md).
- [x] 0.3 Preparation notes summarised (*Extended Embeddings / SECNA++*): [0000_02_ideas-summary.md](docs/0000_02_ideas-summary.md).
- [x] 0.4 Skills brought in, as in hakoni: `skills/` (`workline`, `commit-prep`, `shared-chat-discussion`, `clean-verbatim`), linked from `.claude/skills/` and `.agents/skills/`; `.gitignore` lets `.claude/skills/` through. `commit-prep` adapted: commits only after review.
- [x] 0.5 Repository instructions as in hakoni: `AGENTS.md` (orientation, public-repository rules, skills, workline protocol, **test strategy**, active worklines table), `CLAUDE.md` pointing to it, `docs/LOGBOOK.md`. Done: [AGENTS.md](../../AGENTS.md), [docs/LOGBOOK.md](../../docs/LOGBOOK.md).
- [x] 0.6 Environment and test layout in place:
  - `pyproject.toml`, `uv.lock`, `.python-version` and `pytest.ini` as described in *Environment*; `uv sync` succeeds;
  - `tests/secna/` holds `test_secna.py`, `test_secna_langchain.py` and `conftest.py`, moved from `notebook/` with `git mv`;
  - the paths are fixed (data directory, `.env`, cross-import);
  - the references are updated: README, `env.template` (with `GITHUB_TOKEN`), `presentation/tools/build_cells.py`, `presentation/nb_display.py`, `.gitignore` for the data;
  - `tests/graph-to-vec/` is created, with a README.
- [x] 0.7 Check of 0.6:
  - `uv run pytest --collect-only` finds 8 cells in `test_secna.py` and 11 in `test_secna_langchain.py`; a bare run finds `tests/graph-to-vec/` (no tests yet);
  - `presentation/tools/build_cells.py` still produces the same `nb_cells.js` (empty diff);
  - the cells themselves run in 1.1 (extraction), and later for S and E.
- [ ] 0.8 This plan reviewed and approved by Michaël.
- [ ] 0.9 Step 0 files committed after review (`commit-prep` script, public check passed).
- **Acceptance**:
  - the plan is approved;
  - `tests/` is in place and the SECNA tests run from there with unchanged results;
  - every Step 0 file is reviewed and committed on `workline/graph-to-vec`.

### Step 1 — First look: a PR graph in 3D
**Status**: ✅ Done (2026-12-02), pending Michaël's look at the notes

Back to the first level, the representation. Before any exploitation (clustering, evaluation), take the small corpus, link PRs in one simple way, let a first physical simulation place them in 3D, and look at the result. The tools used here are the simplest at hand. They are not technology choices: those come in Step 2.

- [x] 1.1 **First move: re-extract the whole three-month corpus with the tests** (Michaël, 2026-12-02), before choosing any link. Run the extraction cell of `tests/secna/test_secna_langchain.py` (`-k extract`, a `live` run, ~9 min, cached per day), whose cache also feeds SECNA's embeddings, so that PRs line up for Step 8. Check the counts against the notebook (14,947 PRs, 137 repositories), then list the columns actually available and their fill rates, as the basis for the link choice and for other ideas.
  **Done, with a gap** ([0101_01](docs/0101_01_corpus-extraction.md)): 12,370 PRs · 137 repositories · 1,577 authors, against 14,947 in the talk's run (−17 %, two thirds of it PRs signed by Open SWE). Most likely deleted on GitHub since. Decision needed: today's corpus as the baseline?
- [x] 1.2 Links from the **existing extraction only**, with no extra API call (Q6). Progressively: PR–author and PR–repository first, then PR–label to see what it changes. The obvious hubs (bots, very large repositories, labels on everything) are listed and their handling noted. Agent signatures in descriptions stay out of the graph: they are an evaluation signal (8.2).
  Done: one repository (`langchain-ai/langchain`), PR — author and PR — repository, NetworkX in memory.
- [x] 1.3 A first physical simulation into 3D, as plain as possible (equal repulsion, equal tension), with a fixed seed.
  Done: equal springs, charge on PRs only, hand-written NumPy; 100, 500 and 1,000 PRs all hold a shape; cost quadratic (1,000 PRs = 2 min, the ceiling of the direct method).
- [x] 1.4 A 3D picture of the result (static images from several angles, or a rotating view), stored as test output and looked at.
  Done: Plotly HTML and a three-angle PNG per size, in `tests/graph-to-vec/data/0102/`.
- [x] 1.5 What it shows, in `docs/0105_01_first-look.md`:
  - does structure appear, or a hairball;
  - which hubs dominate;
  - what the picture says about the link chosen;
  - first criteria for **a good link** for the simulation;
  - what would be pleasant to show in a presentation.
  Written: [0105_01_first-look.md](docs/0105_01_first-look.md). A uniform ball: inside one repository the repository link is a hub that carries no information. Followed by 0103 (no repository), 0104 (scaled-down repository spring) and 0105 (projection on the unit sphere). Waiting for Michaël's look.
- [x] 1.6 **Further moves, one test file each** (Michaël's requests, 2026-12-02; see the time log):
  - 0106: a rotating view of the settled sphere (MP4); 0107: HDBSCAN clusters on the sphere (a cluster is an author);
  - 0109–0111: the three largest repositories, two synchronised spheres (cluster / repository) with a frame counter;
  - 0108: the files of every PR from light Git clones ([0108_01](docs/0108_01_git-files.md)); `git_metadata.py`: commit authors, co-authors, references, tracker keys;
  - 0112: the PR properties that link repositories ([0112_01](docs/0112_01_cross-repo-properties.md));
  - 0113–0115: all 4,927 PRs of the three largest repositories with every link type and Michaël's relative stiffnesses, the settling and turn videos, and the same run with author and repository links only as a baseline ([0113_01](docs/0113_01_full-graph.md)).
- **What Step 1 teaches** (input for Steps 2 and 3):
  - the repository is a hub: kept, with a much weaker spring;
  - with author links only, a cluster is an author; the new links lower the dominant author's share (83 % → 67 %) but tighten each repository, since references and issues stay mostly inside one;
  - besides people, path words are the only property that links most PRs across repositories, and the only topical one: see Q9.
- **Acceptance**: a test produces a 3D picture of a real PR graph from a fixed seed; Michaël has looked at it; the first-look note records what it teaches about links. Met, except Michaël's look at [0105_01](docs/0105_01_first-look.md) and [0113_01](docs/0113_01_full-graph.md).

### Step 2 — Progressive ramp-up, towards the technology choices
**Status**: ⏳ Pending (partly anticipated by Step 1's moves, see 2.3)

Progressive, not a survey (Michaël, 2026-12-02). We do not test the whole world and come back to choose. We start from the simplest tools of Step 1, push each one until it shows a limitation that matters, write the limitation down, and only then take the next simplest option that removes it. Each move is one new test file. The technology choices are made when a solution holds, not after a comparison of everything.

- [ ] 2.1 A ramp-up log, `docs/0201_01_ramp-up-log.md`. For each iteration it records what was tried, what it showed, the limitation found, and the next move. Each iteration is a test file `tests/graph-to-vec/test_02NN_<name>.py`, and settled files are not reworked.
- [ ] 2.2 **Graph**: start from the library used in Step 1, with unit tests (build, typed nodes and edges with attributes, save and reload, neighbourhood queries, export to sparse matrices). Move to another option only when a limitation shows. The limitations to watch:
  - persistence, so that the graph is not rebuilt at every run;
  - memory and time at three months, then at one year;
  - use from a notebook (Colab or Codespaces).

  The next options, in order of simplicity, include a file format of the same library, plain tables (DuckDB or SQLite), and an embedded graph database with no server.
- [ ] 2.3 **Simulation**: start from Step 1's simulation and add what the model needs, one thing at a time: node charge, node mass, edge stiffness, *d* > 3, then the size of the corpus. When the simple tool cannot express a need, or does not scale, try the next option: a hand-written NumPy integrator, a Barnes–Hut approximation, or a published method such as Force2Vec or SETSe if an implementation exists.
  Already in place from Step 1 (0113): a hand-written NumPy integrator, charge on PRs only, a stiffness per link type, mass = sum of a node's stiffnesses, repulsion in matrix form (0.4 s per step at 4,927 PRs). Still to do: *d* > 3, robustness across seeds, and Barnes–Hut before going beyond about 5,000 PRs (the direct method is quadratic).
- [ ] 2.4 **Rendering**: from Step 1's picture to a view good enough for a presentation. When the presentation look becomes the question, study the deck's own particle engine and its pseudo-physics (`presentation/index.html`, `presentation/js/gl.js`, `talk.js`, `steps.js`) as the first reuse candidate. If it computes its own motion, it can only be reused as a renderer of exported positions. Otherwise move to the next option (for example a three.js-based viewer). Checks run from pytest (static page generated, headless browser screenshot).
- [ ] 2.5 Reference methods (spectral, node2vec, FastRP and the like) are brought in only when a question needs a point of comparison, not as a survey.
- [ ] 2.6 **Decision: graph store technology**, once one holds at the scale of the next steps. It comes with its tests and numbers, and with what it costs in the final notebook (install, lines). `docs/0206_01_graph-store-choice.md`.
- [ ] 2.7 **Decision: rendering technology**, once one gives the look and the size we need. It comes with screenshots, sizes and frame rates. Judged against its final use, a presentation, and against how simply a notebook can produce what it shows. `docs/0207_01_rendering-choice.md`.
- **Acceptance**: every iteration has its test file and its log entry; Michaël approves the two technology choices.

### Step 3 — Graph schema intent
**Status**: ⏳ Pending
- [ ] 3.1 Inventory of what GitHub exposes per PR, against what `fetch_corpus.py` extracts today:
  - what is already extracted: repository, author, base branch, dates, counters;
  - what is missing: head branch, head repository and fork flag, reviewers and review requests, changed files.
  - Each item is noted with its API cost (same query, or an extra connection per PR), using what Step 1 measured for files.
- [ ] 3.2 Candidate entities and typed relations (for example `contributor —authored→ pr`, `pr —targets→ repo`, `pr —from→ branch`, `contributor —reviewed→ pr`, `pr —touches→ file`), each with direction and a rule for whether it is kept, informed by Step 1's criteria for a good link and by the ramp-up log. Source and target branches are told apart, and so is the identity of the repository a PR comes from (fork or not).
- [ ] 3.3 Stable identifiers (for example `pr:<repo>#<number>`, `user:<login>`, `repo:<org>/<name>`, `branch:<repo>:<ref>`), with timestamps on nodes and edges.
- [ ] 3.4 Intrinsic node properties measurable from activity history (counts, distinct partners, recency, merge ratio, churn), kept **distinct from edge weights**, with the principle "activity is not authority".
- [ ] 3.5 Bots (`is_bot`), deleted accounts (`author: null`), hub files, missing data and their handling.
- [ ] 3.6 The proximity this graph is meant to express (membership, role, path distance), with a few concrete pairs that should end up close and pairs that should end up apart, and the leakage caveat.
- [ ] 3.7 v1 scope decided (Q2), extensions deferred and listed: `docs/0301_01_graph-schema-intent.md`.
- **Acceptance**: Michaël approves the v1 schema, the deferred list and the cost estimates.

### Step 4 — Extraction and graph pipeline
**Status**: ⏳ Pending
- [ ] 4.1 Extraction tests for the v1 fields, reusing the existing approach (one query per day, raw JSON cache, `gh` CLI), without changing the notebook's published behaviour. Run first on one repository and one month.
- [ ] 4.2 Graph construction tests, according to the schema and with the graph store chosen in Step 2, on a small fixture: IDs stable across runs, no duplicate nodes or edges, typed edges, properties present.
- [ ] 4.3 Validation on three months: counts checked against the notebook's corpus (14,947 PRs, 137 repositories), with nodes and edges per type, bots and missing data reported.
- [ ] 4.4 Extension to one year (2025-10-23 → 2026-10-23). Timings, API calls, sizes and memory are recorded in the logbook.
- [ ] 4.5 Graph statistics: degree distributions, components, hubs, bot share. `docs/0405_01_graph-statistics.md`.
- **Acceptance**: the graph is rebuilt from scratch by the Step 4 tests; they pass; statistics recorded for three months and one year.

### Step 5 — Simulation intent, baseline and output contract
**Status**: ⏳ Pending
- [ ] 5.1 Simulation intent: forces (node-borne repulsion through a charge, tension or return force along relations with stiffness and optional rest length, damping), inertial mass treated apart, integration scheme, stopping criteria, dimension *d*, seed. It builds on what Steps 1 and 2 showed. `docs/0501_01_simulation-intent.md`.
- [ ] 5.2 Output contract: format, stable node IDs, coordinates, *d*, parameters, seed, graph version, optional snapshots for replay, and the node metadata that the viewer may show. `docs/0502_01_coordinate-contract.md`, with a validator under test.
- [ ] 5.3 Uniform baseline (all charges, stiffnesses and masses equal), as a standalone component that reads the graph and writes the contract. Tested on a small real subset (one repository, one month).
- [ ] 5.4 Determinism tests: same seed gives the same output, and a different seed gives the same neighbourhoods up to alignment, within a stated tolerance.
- **Acceptance**: the baseline test runs on a real subset, exports a file that passes the validator, and records its convergence.

### Step 6 — Experiments
**Status**: ⏳ Pending
- [ ] 6.1 Protocol: factors, metrics, seeds, subsets and the fixed comparison budget. `docs/0601_01_experiment-protocol.md`. Metrics:
  - convergence (energy, displacement);
  - sensitivity to parameters;
  - repeatability across 5 to 10 aligned seeds;
  - cost (time and memory against N and |E|);
  - neighbourhood quality (graph distance against geometric distance, k-NN preservation on held-out relations).
- [ ] 6.2 Intrinsic node properties alone, from the uniform baseline.
- [ ] 6.3 Edge weights alone.
- [ ] 6.4 Inertial mass and other properties that change the dynamics, as distinct from the equilibrium.
- [ ] 6.5 Dimensionality: 3 against higher *d*; whether higher-dimensional embeddings are worth pursuing.
- [ ] 6.6 Scaling to the full corpus, with the repulsion approximation chosen and measured.
- [ ] 6.7 The same metrics on reference methods, where Step 2 brought any in, on the same graph.
- [ ] 6.8 Report: `docs/0608_01_experiment-report.md`. Every run can be reproduced from its test and contract file.
- **Acceptance**: each factor's effect is measured against the baseline, with seeds and costs; the full corpus has been simulated at least once.

### Step 7 — Web 3D viewer
**Status**: ⏳ Pending (can start once 5.2 is approved, in parallel with Step 6)
- [ ] 7.1 Viewer intent: what it shows, the interactions (camera, node inspection, optional edges, filters, aggregation for large graphs), snapshot replay, the labelled projection when *d* > 3, and the constellation aesthetic (dark background, luminous particles). The rendering technology is the one chosen in Step 2 (2.7). `docs/0701_01_viewer-intent.md`.
- [ ] 7.2 Viewer implemented. It reads only contract files and metadata.
- [ ] 7.3 Tests:
  - it loads the Step 5 baseline and a full-corpus run;
  - a check confirms it contains no layout or force computation;
  - the same file always renders the same positions (screenshot comparison).
- **Acceptance**: a contract file from Step 5 or 6 opens in the browser and is navigable; the projection, if any, is labelled; replay shows the exported snapshots only.

### Step 8 — Tripartite evaluation: semantic, graph, composition
**Status**: ⏳ Pending

How do we judge? Cluster quality is hard to judge: a dense cluster is not necessarily a meaningful one. So the evaluation rests on something objective: **a known signal that a representation isolates, and isolates again consistently**. It starts on the three months of LangChain PRs.

- [ ] 8.1 The three representations of the same PRs, aligned on PR IDs:
  - **S**, the semantic vector: SECNA's embedding, from `tests/secna/`;
  - **G**, the graph vector: the PR nodes' coordinates from the simulation;
  - **S+G**, the normed composition. Each block is normalised, then the blocks are concatenated with explicit weights. Varying the weight from S alone to G alone gives the continuum between the three.
- [ ] 8.2 Known signals, each defined by a rule and **fixed before looking at the results**, with its expected bias written down (Q7). For example:
  - SECNA's "unexpected" cluster: the largest cluster, whose PRs share one sentence. It was found by the semantic map, so it is biased towards S.
  - PRs signed by a coding agent (for example "Made by Open SWE"), a rule on the description that the graph does not state.
  - A coordinated wave across repositories (the same change opened in many repositories).
  - Bot PRs, as a control that the graph states directly, so G is expected to recover it trivially.

  At least one signal is independent of both the graph's edges and SECNA's clusters. `docs/0802_01_known-signals.md`.
- [ ] 8.3 Signal recovery, with the same clustering for every representation (SECNA's k-means, k = 100, and a few other values of k). For each signal and each representation:
  - how well the best cluster matches it (precision, recall, F1);
  - how its members sit among each other's nearest neighbours (precision@k).
- [ ] 8.4 Consistency: the same measures across 5 to 10 seeds of the simulation and of the clustering. A signal counts as found only if it is found again.
- [ ] 8.5 Secondary measures, with their caveat (dense does not mean meaningful): cluster density, silhouette, and agreement between the three partitions (ARI, NMI).
- [ ] 8.6 What the demo will show: as with SECNA, an illustration that the clustering works and gives something, without the validation. The few lines of it are written down with the final notebook's line budget in mind.
- [ ] 8.7 Report with results, limits and possible follow-ups (one year, other signals), without overclaiming. `docs/0807_01_evaluation-report.md`.
- **Acceptance**: for each signal and each representation, recovery and consistency are measured and reproducible from the tests; the report separates results from hypotheses and states each signal's bias.

### Step 9 — Final notebook and presentation (later, not detailed)
**Status**: ⏳ Pending
- [ ] 9.1 To be planned once Step 8 has conclusions: a new notebook (well under 200 lines) and a new presentation, drawn from the settled tests and reports. Close-out: `docs/9999_01_handoff.md`.

---

## Progress tracking ✅

- 🧪 Step 0 — Foundations
- ✅ Step 1 — First look: a PR graph in 3D (pending Michaël's look)
- ⏳ Step 2 — Progressive ramp-up, towards the technology choices
- ⏳ Step 3 — Graph schema intent
- ⏳ Step 4 — Extraction and graph pipeline
- ⏳ Step 5 — Simulation intent, baseline and output contract
- ⏳ Step 6 — Experiments
- ⏳ Step 7 — Web 3D viewer
- ⏳ Step 8 — Tripartite evaluation
- ⏳ Step 9 — Final notebook and presentation (later)

---

## Time log

| Timestamp (`date`) | Update |
|---|---|
| 2026-11-30 19:52 | Intent written and committed on `workline/graph-to-vec` (`242401b`, `8ee11d3`), after the founding discussion. |
| 2026-12-02 00:39 | Skills brought in from hakoni (`workline`, `commit-prep`, `shared-chat-discussion`, `clean-verbatim`). `commit-prep` is adapted to secna: commits only after review. |
| 2026-12-02 00:45 | Founding discussion captured (135 messages), cleaned and translated, with non-public details removed; preparation notes summarised (`0000_01`, `0000_02`). |
| 2026-12-02 00:52 | First plan draft (Steps 0–7), submitted for review. |
| 2026-12-02 ~00:57 | Plan reshaped after Michaël's review: all code as progressive pytest in `tests/` (SECNA tests moved to `tests/secna/`); a step exploring off-the-shelf solutions through training tests; one-year window confirmed; final notebook and presentation added as later work. Nothing executed, nothing committed. |
| 2026-12-02 ~00:59 | Naming confirmed and tests isolated per workline (`tests/graph-to-vec/`); environment proposed on the tanstaafllm model (uv, `pyproject.toml` with dependency groups, `uv.lock`, `pytest.ini`). Q5 closed. |
| 2026-12-02 ~01:01 | `INTENT.md` checked against the plan (the branch / repository-identity point added to the schema step), then removed: the plan is the source of truth and the workline holds only the plan and its docs. |
| 2026-12-02 01:03 | Exploration step reshaped: ramp-up and exploration, closed by two technology choices (persisted graph store, rendering); the deck's own particle engine is studied as a reuse candidate. Non-goal relaxed to allow an embedded, file-based graph store. |
| 2026-12-02 01:04 | Guiding constraint added (Michaël): the final notebook stays well under 200 lines (ideally ~80); every step and both technology choices weigh what they cost there. |
| 2026-12-02 01:13 | Plan restructured (Michaël): new Step 1, a first look (simple PR graph, first 3D simulation, what makes a good link); evaluation rebuilt as tripartite (semantic, graph, normed composition) on known signals and their consistency, starting on three months (Q4 closed); temporal component out of scope; composition moved into scope for the evaluation only. Steps renumbered 0–9. |
| 2026-12-02 01:16 | Step 2 made progressive (Michaël): no survey of everything; start from Step 1's simplest tools, push each until a limitation shows, log it, take the next simplest option; one test file per move; the two technology choices are made when a solution holds. |
| 2026-12-02 01:19 | Q6 partly settled (Michaël): the first look uses the existing extraction only (authors, repositories, metadata already fetched), from `test_secna_langchain.py`'s corpus. |
| 2026-12-02 01:19 | Step 1 starts with re-extracting the full three-month corpus through the SECNA tests, before any link choice (Michaël). |
| 2026-12-02 01:23 | 🟩 go 0.5, 0.6, 0.7, 1.1. Done 0.5–0.7: `AGENTS.md`, `CLAUDE.md`, `docs/LOGBOOK.md`; uv environment (`sentence-transformers` and torch moved to an optional `embed` group after the default sync pulled 5.9 GB of CUDA); SECNA tests moved to `tests/secna/`; checks passed (see logbook). 1.1 blocked: no GitHub token on this machine (`gh` not installed, Git over SSH). |
| 2026-12-02 02:13 | 1.1 done: extraction re-run through `tests/secna/` (first run failed on a non-JSON GitHub answer after 22 days; resumed from the daily cache, passed in 22 min). 12,370 PRs instead of the talk's 14,947; gap analysed (grows over time, two thirds Open SWE-signed PRs). Q8 opened. |
| 2026-12-02 02:31 | Steps 1.2–1.5 (Michaël's go: one repository, 100 → 500 → 1,000 PRs, no run over 2–3 min): `tests/graph-to-vec/test_0102_first_look.py`, 3 passed in 2 min 34 s. The shape holds at every size; cost quadratic (exponent 1.8–2.0), 1,000 PRs = 120 s. Picture: a uniform ball; the repository link is a hub. Dependencies added to `graph-to-vec`: networkx, plotly. |
| 2026-12-02 02:36 | Step 1, second move (Michaël): repository node removed (`test_0103_without_repo.py`). 100 PRs: 65 islands, the shape no longer holds (radius +8 % at the end; test fails as expected), but author clusters appear. Also checked: authors were not outside, single-PR authors sit on their PR, authors with many PRs sit inside. Proposed: the repository back with a much weaker spring. |
| 2026-12-02 02:53 | Step 1, third and fourth moves. 0104: the repository spring scaled to an average author's (Michaël's rule); with dt 0.15 and damping 0.98, 3 passed (shape holds at 100–1,000 PRs). 0105: positions normalised on the unit sphere after a fixed 1,500 steps (Michaël: vectors will be normalised like embeddings, so expansion is no problem); angular criterion < 2°; 6 passed in 4 min 47 s. Without the repository, directions are the most stable (≈ 0.3°) despite expansion; with it ≈ 1°, and the main bot forms a dense patch. |
| 2026-12-02 02:57 | Step 1, fifth move (Michaël): `test_0106_rotation.py`, a 6-second MP4 of a camera turning around the settled sphere (scaled-down repository spring, 1,000 PRs, PRs only); coordinates saved as `.npz`. 1 passed in 2 min 06 s. Earlier three-panel PNGs explained (three camera angles; Matplotlib sorts whole groups by depth, hence the orange artefact). |
| 2026-12-02 03:03 | Step 1, sixth move (Michaël): `test_0107_clusters.py`, HDBSCAN (min_cluster_size 10, outliers kept) on the 1,000 PRs on the sphere, 8-colour round robin, rotating MP4; 1 passed in 11 s. Only 16 (eom) to 18 (leaf) clusters: a cluster is an author (median 73 % dominant author; 12 authors with 10+ PRs in the sample). The geometry encodes authorship only: links across authors are needed. |
| 2026-12-02 03:22 | Step 1, seventh and eighth moves (Michaël): `test_0109_three_repos.py`, the 1,000 most recent PRs of the three largest repositories, one scaled-down spring per repository, 1 passed in 2 min 21 s; 17 clusters (leaf), each within one repository (median 100 %) and mostly one author (93 %). `test_0110_side_by_side.py`: two spheres in sync (cluster / repository colouring), three turns, 18 s MP4; the repositories occupy distinct regions. |
| 2026-12-02 03:28 | PR files from light Git clones (Michaël's idea): `tests/graph-to-vec/git_files.py` (kept as the extraction script), blobless clones in `worklines/graph-to-vec/data/repos/` (gitignored), `refs/pull/<n>/head`, `git diff --name-only`. Probes on `langchain` (36 s) and `docs` (64 s), then the other 135 repositories in 7 min 35 s, no failure, 360 MB. `test_0108_git_files.py` (offline): 91.9 % exact match with GitHub's `fileCount`; 792 merged PRs come out empty (head already in base); fix proposed. [0108_01](docs/0108_01_git-files.md). |
| 2026-12-02 03:28 | 0111: side-by-side video with a frame counter (Michaël). The bicoloured cluster he saw at frame 60 is an author spanning two repositories: 8 of 17 clusters mix repositories (the earlier "median 100 %" hid it). |
| 2026-12-02 03:46 | Cross-repository properties (Michaël): `git_metadata.py` (offline, 75 s, base fix for 0108's empty PRs, `--first-parent` commits): files, commit authors, co-authors, references, tracker keys. `test_0112_cross_repo_properties.py`: people link 84 % of PRs across repos (bot hubs, identities not merged), path words 78 % (85 % among people; topical), labels 65 % (workflow), exact paths 28 % (manifests), references 22 % and tracker keys 8 % (mostly bots). Proposed: add people and path words with proportional springs. [0112_01](docs/0112_01_cross-repo-properties.md). |
| 2026-12-02 ~04:05 | Michaël's relative stiffnesses set (author 1, human co-author 0.7, commit author 0.5, LLM co-author 0, repository 0.02, issue 2, tracker key 3, PR — PR 3, bot × 0.1); option 1 (full run, ~10 min) chosen; autonomous work overnight. |
| 2026-12-02 04:33 | `test_0113_full_graph.py`: all 4,927 PRs of the three largest repositories, every link type, identities merged (1,556); matrix-form repulsion (same forces to 1e-14, 0.4 s/step) and mass = sum of stiffnesses (hubs stable); 1 passed in 10 min 10 s; every step saved (113 MB); directions settle to 1.6°. `test_0114_full_graph_views.py`: 68 clusters, side-by-side and settling videos, 2 passed. `test_0115_baseline_full.py` (same PRs, author + repository only): the new links cut the dominant author from 83 % to 67 % of a cluster, but mix repositories less (2+ repos: 37 → 30). [0113_01](docs/0113_01_full-graph.md). |
| 2026-12-02 ~07:20 | Videos of 0114 regenerated with explicit names (`all-links_4927-prs_…`). |
| 2026-12-02 ~18:30 | Workline bibliography started, apart from the talk's `BIBLIO.md` (Michaël): June's *Internet Visualizations* and the LGL paper ([0000_03](docs/0000_03_bibliography.md)). |
| 2026-12-02 18:42 | Plan brought up to date (Michaël's go): Step 1 marked done with its further moves (1.6) and lessons; Step 2.3 records what is already in place; Q9 (path words) opened. Commit scripts prepared for review. |

---

## Workline artifacts

- [docs/0000_01_founding-discussion.md](docs/0000_01_founding-discussion.md): what was said and decided when the workline was born?
- [docs/0000_02_ideas-summary.md](docs/0000_02_ideas-summary.md): what understanding and preparation does the workline start from?
- [docs/0000_03_bibliography.md](docs/0000_03_bibliography.md): which sources does the workline rely on?
- [docs/0101_01_corpus-extraction.md](docs/0101_01_corpus-extraction.md): what does the re-extracted three-month corpus contain, and does it match the talk's run?
- [docs/0105_01_first-look.md](docs/0105_01_first-look.md): does the simplest physical model hold a shape, at what cost, and what does the first picture say about links?
- [docs/0108_01_git-files.md](docs/0108_01_git-files.md): can we get the files every PR touches from light Git clones, how fast, and how faithfully?
- [docs/0112_01_cross-repo-properties.md](docs/0112_01_cross-repo-properties.md): which PR properties connect PRs of different repositories?
- [docs/0113_01_full-graph.md](docs/0113_01_full-graph.md): with every link type, on all the PRs of the three largest repositories, do clusters span repositories and authors?
