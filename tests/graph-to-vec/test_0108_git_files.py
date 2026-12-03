"""Step 1 — the files of each PR, from light Git clones (git_files.py), checked against GitHub's own count.

The extraction itself is `uv run python tests/graph-to-vec/git_files.py` (network: clones and PR refs; ~8 min for
the 137 repositories). This test only reads its results (worklines/graph-to-vec/data/pr_files/) and compares,
PR by PR, the number of files found in Git with GitHub's `fileCount` from the corpus.

  uv run pytest -s tests/graph-to-vec/test_0108_git_files.py
"""

import json
import pathlib

import pandas as pd
import pytest

from git_files import CORPUS, FILES

OUT = pathlib.Path(__file__).parent / "data/0108"


@pytest.mark.skipif(not any(FILES.glob("*.parquet")), reason="no file lists: run tests/graph-to-vec/git_files.py")
def test_git_files_match_github():
    OUT.mkdir(parents=True, exist_ok=True)

    # The corpus (GitHub's file count per PR) and git_files.py's lists (one row per PR and file).
    corpus = pd.read_parquet(CORPUS, columns=["repo", "iid", "fileCount", "state"])
    files = pd.concat([pd.read_parquet(p) for p in sorted(FILES.glob("*.parquet"))])

    # Number of files found in Git per PR, next to GitHub's; a PR with no row has 0 files in Git.
    n = files.groupby(["repo", "iid"]).size().rename("git")
    m = corpus.set_index(["repo", "iid"]).join(n).fillna({"git": 0})
    empty = (m["git"] == 0) & (m["fileCount"] > 0)

    # Agreement, and the PRs that come out empty in Git although GitHub lists files for them.
    metrics = {"repos": len(list(FILES.glob("*.parquet"))), "repos_with_files": int(files["repo"].nunique()),
               "prs": len(m), "file_rows": len(files),
               "distinct_paths": int(files[["repo", "path"]].drop_duplicates().shape[0]),
               "exact_match": round(float((m["git"] == m["fileCount"]).mean()), 4),
               "within_1": round(float(((m["git"] - m["fileCount"]).abs() <= 1).mean()), 4),
               "empty_in_git_not_on_github": int(empty.sum()),
               "empty_by_state": m[empty]["state"].value_counts().to_dict()}
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print("\n" + json.dumps(metrics))

    # Every repository has its result file, and more than 90 % of the PRs match exactly.
    assert metrics["repos"] == corpus["repo"].nunique()
    assert metrics["exact_match"] > 0.9
