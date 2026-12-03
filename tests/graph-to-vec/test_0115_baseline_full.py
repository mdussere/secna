"""Step 1 — the baseline for 0113–0114: the same 4,927 PRs, PR — author and PR — repository links only.

0114 found that with every link type, clusters span repositories and authors more than before. But the earlier run
(0109) had 1,000 PRs, not 4,927. To know what the new links bring, this test builds the same graph with only the
links of 0109 (PR author 1, repository 0.02; commit authors, co-authors, issues, tickets and PR — PR links at 0),
runs the same simulation and the same clustering, and puts both summaries side by side.

  uv run pytest -s tests/graph-to-vec/test_0115_baseline_full.py
"""

import json
import pathlib

import networkx as nx
import numpy as np
import pandas as pd
import pytest

import test_0113_full_graph as full
from test_0114_full_graph_views import OUT as VIEWS, cluster

OUT = pathlib.Path(__file__).parent / "data/0115"
BASELINE = {"author": 1.0, "coauthor": 0.0, "commit_author": 0.0, "coauthor_llm": 0.0,
            "repo": 0.02, "issue": 0.0, "ticket": 0.0, "pr": 0.0}


def summary(labels, prs):
    """The same per-cluster measures as 0114: repositories and authors mixed in each cluster."""
    # Per cluster: number of repositories and authors, share of the dominant one.
    rows = []
    for c in np.unique(labels[labels >= 0]):
        members = prs[labels == c]
        repo_share = members["repo"].value_counts(normalize=True)
        author_share = members["author"].value_counts(normalize=True)
        rows.append({"size": len(members), "repos": len(repo_share), "top_repo_share": repo_share.iloc[0],
                     "top_author_share": author_share.iloc[0]})
    per = pd.DataFrame(rows)

    # The counts compared between the two runs.
    return {"clusters": len(per), "outliers": int((labels < 0).sum()),
            "clusters_with_2plus_repos": int((per["repos"] >= 2).sum()),
            "clusters_no_repo_over_80pct": int((per["top_repo_share"] <= 0.8).sum()),
            "clusters_no_author_over_50pct": int((per["top_author_share"] <= 0.5).sum()),
            "median_top_author_share": round(float(per["top_author_share"].median()), 3),
            "median_top_repo_share": round(float(per["top_repo_share"].median()), 3)}


@pytest.mark.skipif(not (VIEWS / "labels.npy").exists(), reason="run tests/graph-to-vec/test_0114_full_graph_views.py")
def test_baseline_full(monkeypatch):
    OUT.mkdir(parents=True, exist_ok=True)

    # The same graph builder, with the baseline stiffnesses; people who end up with no link are dropped.
    monkeypatch.setattr(full, "K_LINK", BASELINE)
    G = full.build_graph()
    G.remove_nodes_from([v for v in list(G) if G.degree(v) == 0])
    kinds = pd.Series(nx.get_node_attributes(G, "kind")).value_counts().to_dict()
    assert kinds["pr"] == 4927 and set(kinds) == {"pr", "person", "repo"}

    # The same simulation (1,500 steps); the PRs' final positions on the sphere; the same clustering.
    nodes, trajectory = full.simulate(G)
    assert np.isfinite(trajectory).all()
    pr = np.array([G.nodes[v]["kind"] == "pr" for v in nodes])
    p = full.on_sphere(trajectory[-1])[pr]
    chosen, labels, counts = cluster(p)

    # Repository and author of each PR, in the order of the simulation's nodes.
    corpus = pd.read_parquet(full.CORPUS, columns=["repo", "iid", "author"])
    author = {f"pr:{r}#{i}": a for r, i, a in zip(corpus["repo"], corpus["iid"], corpus["author"])}
    prs = pd.DataFrame({"repo": [G.nodes[v]["repo"] for v in np.array(nodes)[pr]],
                        "author": [author.get(v) or "" for v in np.array(nodes)[pr]]})

    # The every-link run (0114), measured the same way, for the comparison.
    full_nodes = pd.read_parquet(full.OUT / "nodes.parquet")
    full_prs = full_nodes[full_nodes["kind"].eq("pr")].reset_index(drop=True)
    full_prs = full_prs.assign(author=full_prs["node"].map(author).fillna(""))
    comparison = {"baseline (author + repository)": {"method": chosen, "counts": counts, **summary(labels, prs)},
                  "every link type (0113–0114)": summary(np.load(VIEWS / "labels.npy"), full_prs)}
    (OUT / "comparison.json").write_text(json.dumps(comparison, indent=2))
    print("\n" + json.dumps(comparison, indent=2))
    assert counts[chosen] > 1
