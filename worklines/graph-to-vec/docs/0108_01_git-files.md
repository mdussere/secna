# The files of each PR, from light Git clones

> **Question this doc answers:** can we get the files every PR touches without one GitHub API call per PR, how fast, and how faithfully?

## Method (Michaël's idea: clone the repositories)

Script: [`tests/graph-to-vec/git_files.py`](../../../tests/graph-to-vec/git_files.py), run with `uv run python tests/graph-to-vec/git_files.py`. It skips the repositories already done. For each repository it:

1. makes a **blobless bare clone** (`git clone --bare --filter=blob:none --no-tags`): commits and trees, no file contents;
2. lists the PR refs with `ls-remote`, then fetches `refs/pull/<n>/head` for the corpus's PRs. GitHub keeps one such ref per PR, merged or not, so this covers closed and open PRs too, which `main`'s history does not;
3. computes, for each PR, `git diff --name-only --no-renames $(git merge-base <base> <head>) <head>`. Without `--no-renames`, rename detection would download file contents.

Clones go to `worklines/graph-to-vec/data/repos/`, file lists to `worklines/graph-to-vec/data/pr_files/` (one Parquet file per repository). Git ignores both (`worklines/*/data/`).

The check is [`tests/graph-to-vec/test_0108_git_files.py`](../../../tests/graph-to-vec/test_0108_git_files.py). It runs offline and compares, PR by PR, the number of files found in Git with GitHub's `fileCount`.

## Cost

| Step | Result |
|---|---|
| Probe: `langchain` (1,442 PRs) | 36 s (clone 5 s, refs 8 s, diffs 23 s), 47 MB, 99.9 % exact match with `fileCount` |
| Probe: `docs` (1,711 PRs, the largest repository) | 64 s, 45 MB, 97.4 % exact match |
| The other 135 repositories | **7 min 35 s** (estimated 11 min); **no failure**, every PR ref found |
| All 137 repositories | ~9.5 min in total, **360 MB** on disk |

For comparison, the GitHub API would need about 520 GraphQL requests (estimated 10–20 min, with quota and 502s to handle), or about 12,700 REST requests (2 h 30 at least).

## Result

- 87,765 (PR, file) rows, 22,220 distinct (repository, path) pairs, for the 12,370 PRs.
- Overall, **91.9 % exact match** with GitHub's `fileCount`, and 94.1 % within one file.
- **The gap is one known defect: 792 PRs come out empty** (789 merged, 3 closed).
  - Each time, the PR's head is already contained in its base branch: 40 out of 40 checked in a sample. This happens in repositories that merge with merge commits or by rebasing.
  - `merge-base` then returns the head itself, and the diff is empty. The most affected repositories are small ones (`langsmith-cli` 93, `langsmith-go` 63, …).
- Planned fix, offline and to decide: take the base branch **as it was when the PR was created**, `git rev-list -1 --first-parent --before=<createdAt> <base>`, instead of its current tip. It re-runs the diffs only, with no network, in a few minutes.

## Beyond files

The clones also hold the commits' authors and `Co-authored-by` trailers, that is several people per PR. None of this is extracted yet.
