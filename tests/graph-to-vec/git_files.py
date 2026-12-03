"""Files touched by each pull request of the corpus, from light Git clones: no GitHub API call per PR.

For each repository:
  1. a blobless bare clone (`--filter=blob:none`): commits and trees, no file contents;
  2. the refs `refs/pull/<n>/head` of the corpus's PRs (GitHub keeps one per PR, merged or not), listed with
     `ls-remote` first, so that deleted PRs are skipped instead of failing the fetch;
  3. for each PR: `git diff --name-only --no-renames $(git merge-base <base> <head>) <head>`, the files the PR
     changes against its base branch (`--no-renames`: rename detection would download file contents).

Clones go to worklines/graph-to-vec/data/repos/, file lists to worklines/graph-to-vec/data/pr_files/ (both ignored
by Git). A repository already done is skipped.

  uv run python tests/graph-to-vec/git_files.py                       # every repository of the corpus
  uv run python tests/graph-to-vec/git_files.py langchain-ai/docs     # some of them
"""

import pathlib
import shutil
import subprocess
import sys
import time

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
CORPUS = ROOT / "tests/secna/data/langchain_2026-07-23_2026-10-23/corpus.parquet"
DATA = ROOT / "worklines/graph-to-vec/data"
REPOS, FILES = DATA / "repos", DATA / "pr_files"


def git(*args, cwd=None, stdin=None):
    # Run one git command; its standard output, or CalledProcessError on failure.
    return subprocess.run(["git", *args], cwd=cwd, input=stdin, capture_output=True, text=True, check=True).stdout


def clone(repo):
    # One bare, blobless clone per repository (commits and trees only); kept for the next runs.
    path = REPOS / f"{repo.replace('/', '__')}.git"
    if not path.exists():
        REPOS.mkdir(parents=True, exist_ok=True)
        git("clone", "--bare", "--filter=blob:none", "--no-tags", "--quiet", f"https://github.com/{repo}.git", str(path))
    return path


def fetch_prs(path, numbers):
    """Fetch refs/pull/<n>/head for the PRs that still exist; returns the numbers fetched."""
    # The PR refs that GitHub still has (deleted PRs have none).
    listed = git("ls-remote", "origin", "refs/pull/*/head", cwd=path).split()
    existing = {int(ref.split("/")[2]) for ref in listed if ref.startswith("refs/pull/")}

    # Fetch only the corpus's PRs, 500 refspecs at a time, read from stdin.
    wanted = sorted(set(numbers) & existing)
    for i in range(0, len(wanted), 500):
        specs = "".join(f"+refs/pull/{n}/head:refs/pull/{n}/head\n" for n in wanted[i:i + 500])
        git("fetch", "--quiet", "--no-tags", "--stdin", "origin", cwd=path, stdin=specs)
    return wanted


def pr_files(path, prs):
    """One row per (PR, file). `prs`: rows with iid and targetBranch. Returns (files, status per PR)."""
    # The branches that exist today, to know whether a PR's base branch can still be used.
    heads = set(git("for-each-ref", "--format=%(refname:short)", "refs/heads", cwd=path).split())
    rows, status = [], {}

    # For each PR: its head ref, its base branch (or the default branch if it is gone),
    # then the files changed between their merge base and the head.
    for pr in prs.itertuples():
        head = f"refs/pull/{pr.iid}/head"
        base = f"refs/heads/{pr.targetBranch}" if pr.targetBranch in heads else "HEAD"
        try:
            mb = git("merge-base", base, head, cwd=path).strip()
            names = git("diff", "--name-only", "--no-renames", mb, head, cwd=path).splitlines()
        except subprocess.CalledProcessError:
            status[pr.iid] = "error"
            continue
        status[pr.iid] = "ok" if base != "HEAD" else "ok_default_branch"
        rows += [(pr.iid, name) for name in names]
    return pd.DataFrame(rows, columns=["iid", "path"]), status


def size_mb(path):
    # Size on disk of a directory, in MB.
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file()) / 1e6


def run(repo, corpus=None):
    """Clone, fetch and list the files of one repository's PRs; returns timings and counts."""
    # The repository's PRs from the corpus, and where its file list goes.
    corpus = pd.read_parquet(CORPUS, columns=["repo", "iid", "targetBranch", "fileCount"]) if corpus is None else corpus
    prs = corpus[corpus["repo"] == repo]
    out = FILES / f"{repo.replace('/', '__')}.parquet"
    t = {"repo": repo, "prs": len(prs)}

    # Clone, timed.
    t0 = time.perf_counter()
    path = clone(repo)
    t["clone_s"] = round(time.perf_counter() - t0, 1)

    # Fetch the PR refs, timed.
    t0 = time.perf_counter()
    fetched = fetch_prs(path, prs["iid"].tolist())
    t["fetch_s"], t["prs_fetched"] = round(time.perf_counter() - t0, 1), len(fetched)

    # List the files of each fetched PR, timed.
    t0 = time.perf_counter()
    files, status = pr_files(path, prs[prs["iid"].isin(fetched)])
    t["diff_s"] = round(time.perf_counter() - t0, 1)

    # Disk size, errors, PRs computed against the default branch; then save the file list.
    t["disk_mb"] = round(size_mb(path), 1)
    t["errors"] = sum(s == "error" for s in status.values())
    t["default_branch_fallback"] = sum(s == "ok_default_branch" for s in status.values())
    FILES.mkdir(parents=True, exist_ok=True)
    files.assign(repo=repo).to_parquet(out, index=False)
    t["file_rows"] = len(files)
    return t, files


def main(repos):
    # Every repository of the corpus, largest first, unless some are named on the command line.
    corpus = pd.read_parquet(CORPUS, columns=["repo", "iid", "targetBranch", "fileCount"])
    repos = repos or corpus["repo"].value_counts().index.tolist()
    start = time.perf_counter()

    # One repository after the other; skip those already done; report a failure and go on.
    for i, repo in enumerate(repos, 1):
        if (FILES / f"{repo.replace('/', '__')}.parquet").exists():
            print(f"[{i}/{len(repos)}] {repo}: done already")
            continue
        try:
            t, _ = run(repo, corpus)
            print(f"[{i}/{len(repos)}] {t}", flush=True)
        except subprocess.CalledProcessError as e:
            print(f"[{i}/{len(repos)}] {repo}: FAILED {' '.join(e.cmd[:3])} — {e.stderr.strip()[:200]}", flush=True)

    # Total time, size of the clones, free disk space.
    print(f"total {time.perf_counter() - start:.0f} s · clones {size_mb(REPOS):.0f} MB · disk free "
          f"{shutil.disk_usage(DATA).free / 1e9:.0f} GB")


if __name__ == "__main__":
    main(sys.argv[1:])
