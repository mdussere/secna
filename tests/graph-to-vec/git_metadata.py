"""PR metadata from the light Git clones of git_files.py, offline: files, commit authors, co-authors, references.

For each PR of the corpus, in the repository's clone (worklines/graph-to-vec/data/repos/):
  - base: today's base branch, as in git_files.py, except when the PR's head is already contained in it (merged with
    a merge commit or by rebase: git_files.py's empty diffs). Then the base branch **as it was when the PR was
    created** (`git rev-list -1 --first-parent --before=<createdAt>`);
  - files: `git diff --name-only --no-renames $(git merge-base <base> <head>) <head>`;
  - commits: `git log --first-parent --no-merges <merge-base>..<head>` (the branch's own line, not what it merged in): author name and e-mail, `Co-authored-by` trailers, and the
    references found in the messages (`#123`, `owner/repo#123`, GitHub issue or PR URLs, tracker keys `ABC-123`).

Output: worklines/graph-to-vec/data/pr_meta/<owner>__<repo>.parquet (ignored by Git; holds commit e-mails, never
committed). A repository already done is skipped.

  uv run python tests/graph-to-vec/git_metadata.py                    # every repository, 8 in parallel
  uv run python tests/graph-to-vec/git_metadata.py langchain-ai/docs  # some of them
"""

import concurrent.futures
import re
import subprocess
import sys
import time

import pandas as pd

from git_files import CORPUS, DATA, REPOS, git

META = DATA / "pr_meta"
COAUTHOR = re.compile(r"(?im)^co-authored-by:\s*(.+?)\s*<([^>]+)>")
URL_REF = re.compile(r"github\.com/([\w.-]+)/([\w.-]+)/(?:issues|pull)/(\d+)", re.I)
REPO_REF = re.compile(r"(?<![\w/.-])([\w.-]+)/([\w.-]+)#(\d+)\b")
LOCAL_REF = re.compile(r"(?<![\w/#])#(\d+)\b")
TRACKER = re.compile(r"\b([A-Z][A-Z0-9]{1,9}-\d{1,6})\b")


def refs(text, repo):
    """References in a text, as 'owner/repo#n' (a bare #n is the PR's own repository), plus tracker keys."""
    # Cross-repository references (URLs, owner/repo#n), local ones (#n, in the PR's own repository).
    found = {f"{o}/{r}#{n}".lower() for o, r, n in URL_REF.findall(text)}
    found |= {f"{o}/{r}#{n}".lower() for o, r, n in REPO_REF.findall(text)}
    found |= {f"{repo}#{n}".lower() for n in LOCAL_REF.findall(text)}

    # And the tracker keys, apart.
    return sorted(found), sorted(set(TRACKER.findall(text)))


def person(name, email):
    """A stable id for a commit identity: the GitHub login of a noreply address, else the lower-cased e-mail."""
    # A noreply GitHub address carries the login; otherwise the e-mail, or the name if there is no e-mail.
    email = email.strip().lower()
    m = re.match(r"(?:\d+\+)?([^@]+)@users\.noreply\.github\.com", email)
    return f"login:{m.group(1)}" if m else f"email:{email}" if email else f"name:{name.strip().lower()}"


def one_repo(repo, prs):
    # The clone, its branches today, and the PR refs fetched by git_files.py.
    path = REPOS / f"{repo.replace('/', '__')}.git"
    heads = set(git("for-each-ref", "--format=%(refname:short)", "refs/heads", cwd=path).split())
    pulls = set(git("for-each-ref", "--format=%(refname:short)", "refs/pull", cwd=path).split())
    rows = []

    # One row per PR.
    for pr in prs.itertuples():
        head = f"refs/pull/{pr.iid}/head"
        row = {"repo": repo, "iid": pr.iid, "status": "ok", "base": "today"}

        # No ref: the PR was not fetched (deleted on GitHub).
        if f"pull/{pr.iid}/head" not in pulls:
            rows.append({**row, "status": "no_ref"})
            continue

        # Base branch (or the default branch if it is gone); merge base, files, and the branch's own commits.
        base = f"refs/heads/{pr.targetBranch}" if pr.targetBranch in heads else "HEAD"
        try:
            mb = git("merge-base", base, head, cwd=path).strip()
            if mb == git("rev-parse", head, cwd=path).strip():        # head already in the base: base at creation
                at = git("rev-list", "-1", "--first-parent", f"--before={pr.createdAt.isoformat()}", base, cwd=path)
                mb = git("merge-base", at.strip() or base, head, cwd=path).strip()
                row["base"] = "at_creation"
            files = git("diff", "--name-only", "--no-renames", mb, head, cwd=path).splitlines()
            log = git("log", "--first-parent", "--no-merges", "--format=%an%x1f%ae%x1f%B%x1e", f"{mb}..{head}", cwd=path)
        except subprocess.CalledProcessError:
            rows.append({**row, "status": "error"})
            continue

        # Commit authors, co-authors (trailers) and references found in the commit messages.
        commits = [c.split("\x1f", 2) for c in log.split("\x1e") if c.strip()]
        authors = sorted({person(c[0], c[1]) for c in commits if len(c) == 3})
        coauthors = sorted({person(n, e) for c in commits if len(c) == 3 for n, e in COAUTHOR.findall(c[2])})
        commit_refs, commit_keys = refs("\n".join(c[2] for c in commits if len(c) == 3), repo)
        rows.append({**row, "status": "ok" if base != "HEAD" else "ok_default_branch", "files": files,
                     "commits": len(commits), "commit_authors": authors, "coauthors": coauthors,
                     "commit_refs": commit_refs, "commit_keys": commit_keys})

    # Save the repository's rows.
    META.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(META / f"{repo.replace('/', '__')}.parquet", index=False)
    return repo, len(rows)


def main(repos, workers=8):
    # The repositories to do: those named, or all, minus those already done.
    corpus = pd.read_parquet(CORPUS, columns=["repo", "iid", "targetBranch", "createdAt"])
    repos = repos or corpus["repo"].value_counts().index.tolist()
    todo = [r for r in repos if not (META / f"{r.replace('/', '__')}.parquet").exists()]

    # Several repositories at once (git runs as separate processes); report each as it finishes.
    start = time.perf_counter()
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        jobs = {pool.submit(one_repo, r, corpus[corpus["repo"] == r]): r for r in todo}
        for i, job in enumerate(concurrent.futures.as_completed(jobs), 1):
            try:
                repo, n = job.result()
                print(f"[{i}/{len(todo)}] {repo}: {n} PRs ({time.perf_counter() - start:.0f} s)", flush=True)
            except Exception as e:  # report and go on with the other repositories
                print(f"[{i}/{len(todo)}] {jobs[job]}: FAILED {type(e).__name__}: {str(e)[:200]}", flush=True)

    print(f"total {time.perf_counter() - start:.0f} s for {len(todo)} repositories")


if __name__ == "__main__":
    main(sys.argv[1:])
