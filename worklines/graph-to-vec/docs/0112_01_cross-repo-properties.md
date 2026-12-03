# Properties shared across repositories

> **Question this doc answers:** which PR properties, from the corpus and the Git clones, connect PRs of *different* repositories, so that clusters can span several repositories instead of following one author?

## Extraction

- [`tests/graph-to-vec/git_metadata.py`](../../../tests/graph-to-vec/git_metadata.py) runs offline on the clones of [0108_01](0108_01_git-files.md), 8 repositories in parallel. It took **75 s for 136 repositories** (and 28 s for `langchain` alone), with no failure. Output: `worklines/graph-to-vec/data/pr_meta/`, ignored by Git, which holds commit e-mails.
- Per PR it extracts:
  - **files**;
  - **commit authors** and **co-authors** (`Co-authored-by`);
  - **references** in commit messages (`#n`, `owner/repo#n`, GitHub URLs);
  - **tracker keys** (`ABC-123`).
- **Base fix.** It uses today's base branch, except when the PR's head is already contained in it, which is what produced 0108's 792 empty PRs. In that case it uses the base branch as it was when the PR was created. Commits are read with `--first-parent`, so a branch that merged `main` does not import other people's commits.
  - A first try used the base at creation for every PR. It gave 1.73 commit authors per PR, because it counted commits merged in from `main`. It was corrected.
  - On `langchain`: 99.9 % exact match with GitHub's `fileCount`, 1.06 commit authors per PR (5 % of PRs have more than one), co-authors in 16 % of PRs, references in commit messages in 22 %.

## Measure

Test: [`tests/graph-to-vec/test_0112_cross_repo_properties.py`](../../../tests/graph-to-vec/test_0112_cross_repo_properties.py), offline, 6 s, over the 12,370 PRs and 137 repositories. For each family it counts:
- the features found in 2+ repositories;
- **the PRs they link to at least one other repository**;
- the same share recomputed on the PRs opened by people only: the 4,047 PRs opened by a bot are removed, both as the PR and as the PR it links to. A share that collapses without bots means the bots made the link;
- the median number of PRs per shared feature, which tells how much a feature is a hub.

| Family | Features | In 2+ repos | PRs linked across repos | Same, PRs opened by people only (bots excluded) | Median PRs per shared feature | Biggest hubs |
|---|---:|---:|---:|---:|---:|---|
| **people** (PR author, commit authors, co-authors) | 3,003 | 545 | 10,367 (84 %) | 78 % | 6 | bots: about 2,250 PRs in 106 repositories |
| **path words** (words of the file paths, ≤ 2 % of PRs) | 5,236 | 2,068 | 9,682 (78 %) | **85 %** | 11 | `trace`, `messages`, `runtime`, `subagent`, `host` (~220–245 PRs) |
| labels | 185 | 32 | 7,991 (65 %) | 54 % | 208 | `dependencies` (2,342 PRs, 106 repos), `external`, `internal`, `size: xs` |
| exact paths | 25,466 | 267 | 3,518 (28 %) | 20 % | 10 | `package.json`, `README.md`, `uv.lock`, lock files |
| references (issues / PRs cited) | 48,192 | 6,044 | 2,707 (22 %) | 5 % | 4 | an upstream library's issues, cited by dependency-update bots in 53 repositories |
| tracker keys | 801 | 131 | 1,047 (8 %) | 4 % | 4 | mostly security advisories (CVE, GHSA) cited by bots; a few false positives (`UTF-8`, `GPT-4`); two project keys |

## Reading

- **People** connect the most PRs across repositories: 545 identities appear in several repositories. But the big hubs are bots, and the family stays about *who*, which is what today's clusters already follow. Two caveats:
  - identities are not merged yet: a person's GitHub login and their commit e-mail count as two;
  - bots need the same proportional weakening as the repositories.
- **Path words are the only family about *what***, and the only one that is stronger among people than among bots (85 %). Shared words such as `trace`, `messages`, `runtime`, `subagent`, `skill`, `auth` and `thread` link PRs of 20–28 repositories each, with moderate hubs (median 11 PRs). Two limits:
  - generic infrastructure words remain (`gitignore`, `setup`, `tsconfig`, `conftest`, `contributing`) and call for a stop list;
  - the 2 % cut removes some topical words, which should be checked (for example `anthropic`, `openai`).

  They are file names, not the PRs' text. Whether they respect the non-goal "no text semantics in the graph" is a decision to make.
- **References, in detail** (after Michaël's question):
  - The 48,192 features are the distinct issues or PRs cited. Bots make 104,000 of the 112,000 citations: they copy release notes, with a median of 22 references per PR and up to 394. A person cites a median of one.
  - The 22 % cross-repository share is mostly bots citing the same upstream issues. Among people, 241 targets are cited from 2+ repositories, each from 5 at most.
  - **But a reference whose target is a PR of the corpus is a direct PR → PR link**, through neither an author nor a repository. There are 15,308 such links, touching 5,354 PRs (43 %):
    - 9,974 of them cross repositories;
    - 11,534 (75 %) join different authors;
    - 3,384 come from people, of which 1,374 join different authors (1,404 PRs, 11 %).
  - They are qualitative ("this PR relates to that one") and they break the "one cluster = one author" pattern. **They go into the graph as PR — PR springs**, weakened by the proportional rule for PRs that cite many (release PRs, bots).
- **Tickets** (Michaël's question): how many distinct tickets do PRs cite?
  - **GitHub issues.** A `repo#n` reference is an issue when `n` is not a PR number of that repository. All PR numbers come from `git ls-remote`, without the API, and are cached in `worklines/graph-to-vec/data/pr_numbers.json`. This works for the 137 corpus repositories only. Among PRs opened by people:
    - **1,974 distinct issues** cited, by 2,604 PRs;
    - **563 issues cited by 2+ PRs, linking 1,470 PRs** (median 2 PRs per issue, at most 54);
    - only 35 issues cited from 2+ repositories, and 89 citations of another repository's issue.

    Bots' counts (28,000 "issues") are artefacts: release-note numbers of upstream libraries, wrongly resolved to the PR's own repository.
  - **Tracker keys** (`ABC-123`, without CVE, GHSA and false positives such as `UTF-8`). Among people: **369 distinct keys** under 62 prefixes, cited by 444 PRs; 98 keys cited by 2+ PRs; 17 cited from 2+ repositories.
  - Reading: issues are a good link, mostly *within* a repository, and possibly between different authors (not measured yet). Across repositories they are rare. Proposed: `issue` (and tracker-key) nodes linked to the PRs that cite them, with proportional springs.
- **Labels** mostly describe workflow (`dependencies`, `external`, `internal`, sizes), not topics, and each is shared by few repositories.
- **Exact paths** only share manifests and lock files: hubs with no topic.
- **Tracker keys** are rare among people (4 %) and mostly security advisories cited by bots. Little value for clustering.

## Next move (proposal)

Add to the graph:
- **references to other PRs of the corpus**, as PR — PR springs;
- **people** (PR author + commit authors + co-authors, with logins and e-mails merged where possible);
- **path words** (after a stop list).

Give each its proportional spring, Michaël's rule as for the repositories: k × mean degree / degree. Run on the three-repository sample. Then measure the share of clusters that span several repositories, against 8 of 17 today.
