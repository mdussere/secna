"""Step 1 — which PR properties are shared across repositories? (the links that could make multi-repository clusters)

Michaël, 2026-12-02: today's clusters are one author each. Look for properties found in several repositories, so
that PRs of different repositories attract each other. Families, from the corpus and the Git metadata
(git_metadata.py, worklines/graph-to-vec/data/pr_meta/):

  people       the PR's author, its commits' authors and co-authors (`Co-authored-by`)
  references   issues or PRs cited (`#n`, `owner/repo#n`, GitHub URLs) in the description or the commit messages
  tracker      tracker keys `ABC-123` in the description or the commit messages
  labels       the PR's labels
  paths        exact file paths
  path words   words of the file paths (split on / . _ -), kept when present in at most 2 % of the PRs

For each family: features found in 2+ repositories, the PRs they connect to another repository, the biggest hubs.
People and tracker keys are reported as counts only. Offline.

  uv run pytest -s tests/graph-to-vec/test_0112_cross_repo_properties.py
"""

import json
import pathlib
import re
from collections import defaultdict

import pandas as pd
import pytest

from git_files import CORPUS
from git_metadata import META, refs

OUT = pathlib.Path(__file__).parent / "data/0112"
MAX_DF = 0.02     # path words in more PRs than this are generic (src, tests, py, …)
SHOW_HUBS = {"references", "labels", "paths", "path words"}


def path_words(paths):
    # Split each path on / . _ - and spaces; keep words of 3+ letters that are not plain numbers.
    return {w for p in paths for w in re.split(r"[/._\-\s]+", p.lower()) if len(w) >= 3 and not w.isdigit()}


def load():
    # The corpus (author, bot flag, labels, description) joined with git_metadata.py's per-PR metadata.
    corpus = pd.read_parquet(CORPUS, columns=["repo", "iid", "author", "author_bot", "labels", "description"])
    meta = pd.concat([pd.read_parquet(p) for p in sorted(META.glob("*.parquet"))])
    df = corpus.merge(meta, on=["repo", "iid"], how="left")

    # PRs missing from the metadata get empty lists instead of NaN.
    for col in ["files", "commit_authors", "coauthors", "commit_refs", "commit_keys"]:
        df[col] = df[col].map(lambda v: list(v) if v is not None and not isinstance(v, float) else [])
    return df


def families(df):
    # References and tracker keys found in each PR's description.
    desc = [refs(d or "", r) for d, r in zip(df["description"], df["repo"])]

    # People: the PR's author (GitHub login) plus its commits' authors and co-authors.
    people = [({f"login:{a.lower()}"} if isinstance(a, str) else set()) | set(ca) | set(co)
              for a, ca, co in zip(df["author"], df["commit_authors"], df["coauthors"])]

    # Path words, minus the generic ones: those found in more than MAX_DF of the PRs.
    words = [path_words(f) for f in df["files"]]
    df_words = pd.Series([w for ws in words for w in ws]).value_counts() / len(df)
    generic = set(df_words[df_words > MAX_DF].index)

    # One set of features per PR, per family.
    return {
        "people": people,
        "references": [set(d[0]) | set(c) for d, c in zip(desc, df["commit_refs"])],
        "tracker": [set(d[1]) | set(k) for d, k in zip(desc, df["commit_keys"])],
        "labels": [{label.lower() for label in ls} for ls in df["labels"]],
        "paths": [set(f) for f in df["files"]],
        "path words": [ws - generic for ws in words],
    }


def measure(repos, features):
    # For each feature, the PRs that have it, and the repositories they come from.
    holders = defaultdict(set)                          # feature -> indexes of the PRs that have it
    for i, fs in enumerate(features):
        for f in fs:
            holders[f].add(i)
    spread = {f: {repos[i] for i in idx} for f, idx in holders.items()}

    # Features shared by 2+ repositories, the PRs they link across repositories, the biggest of them.
    cross = {f for f, rs in spread.items() if len(rs) >= 2}
    covered = {i for f in cross for i in holders[f]}
    hubs = sorted(cross, key=lambda f: -len(holders[f]))[:8]

    # Counts for the table.
    return {"features": len(holders), "cross_repo_features": len(cross),
            "prs_with_feature": sum(1 for fs in features if fs),
            "prs_linked_across_repos": len(covered), "share_linked": round(len(covered) / len(features), 3),
            "median_prs_per_cross_feature": float(pd.Series([len(holders[f]) for f in cross]).median()) if cross else 0,
            "hubs": [(f, len(holders[f]), len(spread[f])) for f in hubs]}


@pytest.mark.skipif(not any(META.glob("*.parquet")), reason="no metadata: run tests/graph-to-vec/git_metadata.py")
def test_cross_repo_properties():
    OUT.mkdir(parents=True, exist_ok=True)

    # Load the PRs and build the feature families.
    df = load()
    repos = df["repo"].tolist()
    fams = families(df)

    # Measure each family on all PRs, and on the PRs opened by people (bots excluded).
    humans = ~df["author_bot"].to_numpy()
    results = {}
    for name, feats in fams.items():
        r = measure(repos, feats)
        r_h = measure([rp for rp, h in zip(repos, humans) if h], [f for f, h in zip(feats, humans) if h])
        r["share_linked_humans_only"] = r_h["share_linked"]

        # People and tracker keys: counts only, identities stay out of the outputs.
        if name not in SHOW_HUBS:
            r["hubs"] = [(None, n, k) for _, n, k in r["hubs"]]  # identities stay out of the outputs
        results[name] = r

    # The tracker keys' most frequent prefixes, as counts.
    prefixes = pd.Series([k.split("-")[0] for ks in fams["tracker"] for k in ks]).value_counts().head(8)
    results["tracker"]["top_prefixes_counts"] = prefixes.tolist()

    # Save, print one line per family, and check that every family found something.
    (OUT / "metrics.json").write_text(json.dumps(results, indent=2, default=str))
    print()
    for name, r in results.items():
        print(f"{name:11s} features {r['features']:6d} · in 2+ repos {r['cross_repo_features']:5d} · PRs linked across "
              f"repos {r['prs_linked_across_repos']:5d} ({r['share_linked']:.0%}; humans only {r['share_linked_humans_only']:.0%})"
              f" · median PRs per shared feature {r['median_prs_per_cross_feature']:.0f}")
        print(f"            hubs (feature, PRs, repos): {r['hubs'][:5]}")
    assert all(r["features"] > 0 for r in results.values())
