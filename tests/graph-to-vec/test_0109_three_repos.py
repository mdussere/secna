"""Step 1 — first look, seventh move: three repositories instead of one.

Michaël, 2026-12-02: the same pipeline as 0104–0107, on the 1,000 most recent PRs of the three repositories with the
most PRs. Graph: PRs, their authors and their repositories; PR — author springs K; each PR — repository spring
scaled by Michaël's rule (mean PRs per author / PRs in that repository); charge on PRs only. Simulation as 0105
(fixed steps), projection on the unit sphere, HDBSCAN (min_cluster_size 10, outliers kept), 8 colours in round
robin, rotating videos of the PRs: one coloured by cluster, one by repository.

  uv run pytest -s tests/graph-to-vec/test_0109_three_repos.py
"""

import json
import pathlib
import shutil

import matplotlib
import networkx as nx
import numpy as np
import pandas as pd
import pytest
from sklearn.cluster import HDBSCAN

from test_0102_first_look import CORPUS, K
from test_0105_sphere import on_sphere, simulate
from test_0107_clusters import MIN_CLUSTER_SIZE, PALETTE, TARGET, colours

matplotlib.use("Agg")
import matplotlib.animation as animation  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = pathlib.Path(__file__).parent / "data/0109"
N, N_REPOS, FRAMES, FPS = 1000, 3, 180, 30


def build_graph(n=N, n_repos=N_REPOS):
    # The repositories with the most PRs, then the n most recent PRs among them (n in total, not per repository).
    df = pd.read_parquet(CORPUS, columns=["repo", "iid", "author", "createdAt"])
    repos = df["repo"].value_counts().index[:n_repos].tolist()
    df = df[df["repo"].isin(repos)].nlargest(n, "createdAt")

    # Nodes typed by `kind` (PRs and repositories also carry their repository); PR — author springs K.
    G = nx.Graph(repos=repos)
    for pr in df.itertuples():
        p, r = f"pr:{pr.repo}#{pr.iid}", f"repo:{pr.repo}"
        G.add_node(p, kind="pr", repo=pr.repo)
        G.add_node(r, kind="repo", repo=pr.repo)
        G.add_edge(p, r)
        if pr.author:
            G.add_node(f"user:{pr.author}", kind="author")
            G.add_edge(p, f"user:{pr.author}", k=K)

    # Michaël's rule, per repository: K × (mean PRs per author) / (PRs in that repository).
    mean_author = np.mean([G.degree(a) for a, kind in G.nodes(data="kind") if kind == "author"])
    G.graph["k_repo"] = {}
    for r in [node for node, kind in G.nodes(data="kind") if kind == "repo"]:
        k = K * mean_author / G.degree(r)
        nx.set_edge_attributes(G, {(p, r): k for p in G[r]}, "k")
        G.graph["k_repo"][r] = round(k, 4)
    return G


def rotation(points, point_colours, title, path):
    # One scatter of the points on the sphere (a single group: depth shading only), dark background, no axes.
    fig = plt.figure(figsize=(7, 7), facecolor="#0b0d12")
    ax = fig.add_subplot(projection="3d", facecolor="#0b0d12")
    ax.scatter(*points.T, s=7, c=point_colours, depthshade=True, linewidths=0)
    ax.set_box_aspect((1, 1, 1))
    ax.set(xlim=(-1.05, 1.05), ylim=(-1.05, 1.05), zlim=(-1.05, 1.05))
    ax.set_axis_off()
    fig.suptitle(title, color="#ddd", fontsize=10)
    fig.subplots_adjust(0, 0, 1, 0.95)

    # One camera turn; MP4 with ffmpeg, otherwise GIF. Returns the file written.
    anim = animation.FuncAnimation(fig, lambda i: ax.view_init(elev=20, azim=360 * i / FRAMES) or (),
                                   frames=FRAMES, interval=1000 / FPS)
    if shutil.which("ffmpeg"):
        path = path.with_suffix(".mp4")
        anim.save(path, writer=animation.FFMpegWriter(fps=FPS, bitrate=2400), dpi=110)
    else:
        path = path.with_suffix(".gif")
        anim.save(path, writer=animation.PillowWriter(fps=FPS), dpi=80)
    plt.close(fig)
    return path


@pytest.mark.skipif(not CORPUS.exists(), reason="no corpus: run tests/secna/test_secna_langchain.py -k extract")
def test_three_repos():
    OUT.mkdir(parents=True, exist_ok=True)

    # Build the graph: N PRs, three repositories, one connected piece.
    G = build_graph()
    kinds = pd.Series(nx.get_node_attributes(G, "kind")).value_counts().to_dict()
    assert kinds["pr"] == N and kinds["repo"] == N_REPOS and nx.is_connected(G)

    # Simulate once and save the coordinates (with the 80 % snapshot), or reload them.
    coords = OUT / f"three_repos_{N}.npz"
    if coords.exists():
        saved = np.load(coords, allow_pickle=False)
        nodes, x = list(saved["nodes"]), saved["x"]
    else:
        nodes, mid, x = simulate(G)
        np.savez(coords, nodes=np.array(nodes), x=x, mid=mid)
        u_mid = on_sphere(mid)

    # Project on the unit sphere and keep the PRs.
    pr = np.array([G.nodes[node]["kind"] == "pr" for node in nodes])
    u = on_sphere(x)
    p = u[pr]

    # HDBSCAN with both selection methods; keep the one closer to the target number of clusters.
    runs = {}
    for method in ["eom", "leaf"]:
        labels = HDBSCAN(min_cluster_size=MIN_CLUSTER_SIZE, cluster_selection_method=method).fit_predict(p)
        sizes = np.bincount(labels[labels >= 0])
        runs[method] = {"labels": labels, "clusters": int(len(sizes)), "outliers": int((labels < 0).sum()),
                        "largest": int(sizes.max()) if len(sizes) else 0}
    chosen = min(runs, key=lambda m: abs(runs[m]["clusters"] - TARGET))
    labels = runs[chosen]["labels"]

    # Two videos of the same sphere: coloured by cluster, and coloured by repository (one palette colour each).
    pr_repos = np.array([G.nodes[node]["repo"] for node in np.array(nodes)[pr]])
    repo_colour = {r: PALETTE[i] for i, r in enumerate(G.graph["repos"])}
    title = " · ".join(r.split("/")[1] for r in G.graph["repos"])
    v1 = rotation(p, colours(labels), f"{title} · {N} PRs · HDBSCAN ({chosen}, min {MIN_CLUSTER_SIZE}): "
                  f"{runs[chosen]['clusters']} clusters, {runs[chosen]['outliers']} outliers in grey",
                  OUT / f"rotation_clusters_{N}")
    v2 = rotation(p, [repo_colour[r] for r in pr_repos],
                  " · ".join(f"{r.split('/')[1]} ({c})" for r, c in [(r, repo_colour[r]) for r in G.graph["repos"]])
                  + f" · {N} PRs", OUT / f"rotation_repos_{N}")

    # How much each cluster is one repository, and one author: the share of its dominant value.
    authors = np.array([next((a for a in G[node] if G.nodes[a]["kind"] == "author"), "") for node in np.array(nodes)[pr]])
    share = lambda keys: [pd.Series(keys[labels == c]).value_counts(normalize=True).iloc[0]  # noqa: E731
                          for c in np.unique(labels[labels >= 0])]

    # Metrics (the angular stability only when the simulation ran in this call).
    metrics = {"repos": G.graph["repos"], "prs_per_repo": pd.Series(pr_repos).value_counts().to_dict(),
               "nodes": kinds, "k_repo": G.graph["k_repo"],
               "clusters": {m: {k: v for k, v in r.items() if k != "labels"} for m, r in runs.items()},
               "chosen": chosen, "median_dominant_repo_share": round(float(np.median(share(pr_repos))), 3),
               "median_dominant_author_share": round(float(np.median(share(authors))), 3),
               "videos": [str(v1), str(v2)]}
    if "u_mid" in locals():
        metrics["angle_tail_mean_deg"] = round(float(np.degrees(np.arccos(np.clip((u_mid * u).sum(1), -1, 1))).mean()), 3)
    (OUT / f"metrics_{N}.json").write_text(json.dumps(metrics, indent=2))
    print("\n" + json.dumps(metrics))

    # Finite positions, and some structure found.
    assert np.isfinite(x).all()
    assert runs[chosen]["clusters"] > 1
