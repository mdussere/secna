"""Step 1 — first look, sixth move: HDBSCAN on the 1,000 PRs on the sphere, coloured, then the rotating view.

Michaël, 2026-12-02: cluster the PRs (HDBSCAN, min_cluster_size 10, aiming at about a hundred clusters), keep the
outliers as outliers (never reassigned to a cluster), colour with a small palette (8 colours) in round robin from
the largest cluster to the smallest, then render the rotating view of 0106. A rendering aid, not an evaluation.

Input: 0106's saved coordinates (scaled-down repository spring, 1,000 PRs), PRs only, on the unit sphere.
HDBSCAN's two selection methods are both run: "eom" (its default, fewer and larger clusters) and "leaf" (finer).
The one closer to a hundred clusters is drawn.

  uv run pytest -s tests/graph-to-vec/test_0107_clusters.py
"""

import json
import pathlib
import shutil

import matplotlib
import numpy as np
import pytest
from sklearn.cluster import HDBSCAN

from test_0102_first_look import REPO
from test_0104_weak_repo import build_graph
from test_0105_sphere import on_sphere

matplotlib.use("Agg")
import matplotlib.animation as animation  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

COORDS = pathlib.Path(__file__).parent / "data/0106/weak_repo_1000.npz"
OUT = pathlib.Path(__file__).parent / "data/0107"
N, MIN_CLUSTER_SIZE, TARGET, FRAMES, FPS = 1000, 10, 100, 180, 30
PALETTE = ["#4C9BE8", "#F2A541", "#E8505B", "#5CC98B", "#B07CE8", "#F2E35C", "#4FD1D9", "#F27FB8"]
NOISE = "#3a3f4b"


def colours(labels):
    """Round robin on PALETTE, from the largest cluster to the smallest; outliers (-1) in grey."""
    # Rank the clusters by size, largest first (stable order for ties).
    ids, sizes = np.unique(labels[labels >= 0], return_counts=True)
    order = ids[np.argsort(-sizes, kind="stable")]
    rank = {c: i for i, c in enumerate(order)}

    # The cluster of rank r gets colour r modulo the palette size; outliers stay grey.
    return np.array([NOISE if lab < 0 else PALETTE[rank[lab] % len(PALETTE)] for lab in labels])


@pytest.mark.skipif(not COORDS.exists(), reason="no coordinates: run tests/graph-to-vec/test_0106_rotation.py")
def test_clusters():
    OUT.mkdir(parents=True, exist_ok=True)

    # 0106's saved coordinates, projected on the unit sphere (centred on all nodes, as in 0105–0106); PRs only.
    saved = np.load(COORDS, allow_pickle=False)
    nodes, x = list(saved["nodes"]), saved["x"]
    G = build_graph(N)
    pr = np.array([G.nodes[node]["kind"] == "pr" for node in nodes])
    p = on_sphere(x)[pr]
    assert len(p) == N

    # HDBSCAN with both selection methods; outliers (label -1) are kept as they are.
    runs = {}
    for method in ["eom", "leaf"]:
        labels = HDBSCAN(min_cluster_size=MIN_CLUSTER_SIZE, cluster_selection_method=method).fit_predict(p)
        sizes = np.bincount(labels[labels >= 0])
        runs[method] = {"labels": labels, "clusters": int(len(sizes)), "outliers": int((labels < 0).sum()),
                        "largest": int(sizes.max()) if len(sizes) else 0,
                        "median_size": float(np.median(sizes)) if len(sizes) else 0}

    # Keep the method whose number of clusters is closer to the target, and save its labels.
    chosen = min(runs, key=lambda m: abs(runs[m]["clusters"] - TARGET))
    labels = runs[chosen]["labels"]
    assert runs[chosen]["clusters"] > 1, "HDBSCAN found no structure"
    np.savez(OUT / f"clusters_{N}.npz", nodes=np.array(nodes)[pr], labels=labels, method=chosen)

    # One scatter coloured by cluster (a single group: no block-sorting artefact), dark background.
    fig = plt.figure(figsize=(7, 7), facecolor="#0b0d12")
    ax = fig.add_subplot(projection="3d", facecolor="#0b0d12")
    ax.scatter(*p.T, s=7, c=colours(labels), depthshade=True, linewidths=0)
    ax.set_box_aspect((1, 1, 1))
    ax.set(xlim=(-1.05, 1.05), ylim=(-1.05, 1.05), zlim=(-1.05, 1.05))
    ax.set_axis_off()
    r = runs[chosen]
    fig.suptitle(f"{REPO} · {N} PRs · HDBSCAN ({chosen}, min {MIN_CLUSTER_SIZE}): "
                 f"{r['clusters']} clusters, {r['outliers']} outliers in grey", color="#ddd", fontsize=10)
    fig.subplots_adjust(0, 0, 1, 0.95)

    # The camera turns once around the sphere; MP4 with ffmpeg, otherwise GIF.
    anim = animation.FuncAnimation(fig, lambda i: ax.view_init(elev=20, azim=360 * i / FRAMES) or (),
                                   frames=FRAMES, interval=1000 / FPS)
    if shutil.which("ffmpeg"):
        video = OUT / f"rotation_clusters_{N}.mp4"
        anim.save(video, writer=animation.FFMpegWriter(fps=FPS, bitrate=2400), dpi=110)
    else:
        video = OUT / f"rotation_clusters_{N}.gif"
        anim.save(video, writer=animation.PillowWriter(fps=FPS), dpi=80)
    plt.close(fig)

    # Metrics of both methods, and which one was drawn.
    metrics = {m: {k: v for k, v in r.items() if k != "labels"} for m, r in runs.items()}
    metrics["chosen"] = chosen
    (OUT / f"metrics_{N}.json").write_text(json.dumps(metrics, indent=2))
    print("\n" + json.dumps(metrics))
    assert video.exists() and video.stat().st_size > 0
