"""Step 1 — first look, eighth move: clusters and repositories side by side, turning together.

Michaël, 2026-12-02: one video, two spheres turning in sync, coloured by HDBSCAN cluster (left) and by repository
(right), so that one sees whether each cluster belongs to one repository or another. Three full turns, long enough
to show. Input: 0109's saved coordinates (1,000 most recent PRs of the three largest repositories); no new simulation.

  uv run pytest -s tests/graph-to-vec/test_0110_side_by_side.py
"""

import json
import pathlib
import shutil

import matplotlib
import numpy as np
import pytest
from sklearn.cluster import HDBSCAN

from test_0105_sphere import on_sphere
from test_0107_clusters import MIN_CLUSTER_SIZE, PALETTE, TARGET, colours
from test_0109_three_repos import N, OUT as COORDS_DIR, build_graph

matplotlib.use("Agg")
import matplotlib.animation as animation  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

COORDS = COORDS_DIR / f"three_repos_{N}.npz"
OUT = pathlib.Path(__file__).parent / "data/0110"
TURNS, FRAMES_PER_TURN, FPS = 3, 180, 30


@pytest.mark.skipif(not COORDS.exists(), reason="no coordinates: run tests/graph-to-vec/test_0109_three_repos.py")
def test_side_by_side():
    OUT.mkdir(parents=True, exist_ok=True)

    # 0109's saved coordinates, projected on the unit sphere; PRs only.
    saved = np.load(COORDS, allow_pickle=False)
    nodes, x = np.array(saved["nodes"]), saved["x"]
    G = build_graph()
    pr = np.array([G.nodes[node]["kind"] == "pr" for node in nodes])
    p = on_sphere(x)[pr]

    # HDBSCAN with both selection methods; keep the one closer to the target number of clusters.
    runs = {m: HDBSCAN(min_cluster_size=MIN_CLUSTER_SIZE, cluster_selection_method=m).fit_predict(p)
            for m in ["eom", "leaf"]}
    chosen = min(runs, key=lambda m: abs(len(set(runs[m]) - {-1}) - TARGET))
    labels = runs[chosen]
    n_clusters, n_out = len(set(labels) - {-1}), int((labels < 0).sum())

    # One palette colour per repository.
    repos = G.graph["repos"]
    pr_repos = np.array([G.nodes[node]["repo"] for node in nodes[pr]])
    repo_colour = {r: PALETTE[i] for i, r in enumerate(repos)}

    # Two spheres side by side: coloured by cluster (left) and by repository (right).
    fig = plt.figure(figsize=(14, 7.4), facecolor="#0b0d12")
    axes = []
    for i, (c, title) in enumerate([
            (colours(labels), f"by cluster · HDBSCAN ({chosen}, min {MIN_CLUSTER_SIZE}): "
                              f"{n_clusters} clusters, {n_out} outliers in grey"),
            ([repo_colour[r] for r in pr_repos], "by repository")]):
        ax = fig.add_subplot(1, 2, i + 1, projection="3d", facecolor="#0b0d12")
        ax.scatter(*p.T, s=7, c=c, depthshade=True, linewidths=0)
        ax.set_box_aspect((1, 1, 1))
        ax.set(xlim=(-1.05, 1.05), ylim=(-1.05, 1.05), zlim=(-1.05, 1.05))
        ax.set_axis_off()
        ax.set_title(title, color="#ddd", fontsize=10)
        axes.append(ax)

    # A legend of the repositories' colours, the title, the layout.
    handles = [plt.Line2D([], [], marker="o", ls="", color=repo_colour[r], label=r.split("/")[1]) for r in repos]
    fig.legend(handles=handles, loc="lower right", labelcolor="#ddd", facecolor="#0b0d12", edgecolor="#0b0d12")
    fig.suptitle(f"{N} most recent PRs of {', '.join(r.split('/')[1] for r in repos)} · on the unit sphere",
                 color="#ddd")
    fig.subplots_adjust(0, 0.02, 1, 0.92, wspace=0)

    # Three full turns.
    frames = TURNS * FRAMES_PER_TURN

    # Each frame: the same camera angle on both spheres.
    def turn(i):
        for ax in axes:                                     # the same camera on both spheres
            ax.view_init(elev=20, azim=360 * i / FRAMES_PER_TURN)
        return ()

    # Write an MP4 with ffmpeg when it is installed, otherwise a GIF.
    anim = animation.FuncAnimation(fig, turn, frames=frames, interval=1000 / FPS)
    if shutil.which("ffmpeg"):
        video = OUT / f"side_by_side_{N}.mp4"
        anim.save(video, writer=animation.FFMpegWriter(fps=FPS, bitrate=3600), dpi=100)
    else:
        video = OUT / f"side_by_side_{N}.gif"
        anim.save(video, writer=animation.PillowWriter(fps=FPS), dpi=70)
    plt.close(fig)

    # Metrics of the video.
    metrics = {"video": str(video), "frames": frames, "fps": FPS, "seconds": frames / FPS, "turns": TURNS,
               "clusters": n_clusters, "outliers": n_out, "method": chosen,
               "size_kb": video.stat().st_size // 1024}
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print("\n" + json.dumps(metrics))
    assert video.exists() and video.stat().st_size > 0
