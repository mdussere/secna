"""Step 1 — views of 0113's full graph: clusters, the side-by-side turn, and how the PRs settle.

From 0113's saved positions only (no simulation here):
  1. the final positions of the PRs, projected on the unit sphere, clustered with HDBSCAN (min_cluster_size 10,
     outliers kept), with how many clusters span several repositories and several authors;
  2. the side-by-side video (by cluster / by repository), three turns, frame counter and legend at the top;
  3. the settling animation: the PRs on the sphere step after step, from the random start to the end, coloured by
     their final cluster and by repository, with the simulation step shown.

  uv run pytest -s tests/graph-to-vec/test_0114_full_graph_views.py
"""

import json
import pathlib
import shutil

import matplotlib
import numpy as np
import pandas as pd
import pytest
from sklearn.cluster import HDBSCAN

from test_0102_first_look import CORPUS
from test_0107_clusters import MIN_CLUSTER_SIZE, PALETTE, colours
from test_0113_full_graph import OUT as SIM, STEPS, on_sphere

matplotlib.use("Agg")
import matplotlib.animation as animation  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = pathlib.Path(__file__).parent / "data/0114"
TARGET, FPS = 100, 30
TURNS, FRAMES_PER_TURN = 3, 180
SETTLE_EVERY = 5                 # one animation frame every 5 simulation steps: 301 frames, 10 s


def load():
    """The trajectory (memory-mapped), the PRs' rows, their repository and their author."""
    trajectory = np.load(SIM / "trajectory.npy", mmap_mode="r")
    nodes = pd.read_parquet(SIM / "nodes.parquet")
    pr = nodes["kind"].eq("pr").to_numpy()

    # The author of each PR, from the corpus, for the "one author per cluster?" measure.
    corpus = pd.read_parquet(CORPUS, columns=["repo", "iid", "author"])
    author = {f"pr:{r}#{i}": a for r, i, a in zip(corpus["repo"], corpus["iid"], corpus["author"])}
    prs = nodes[pr].assign(author=lambda d: d["node"].map(author).fillna(""))
    return trajectory, pr, prs.reset_index(drop=True)


def cluster(points):
    """HDBSCAN with both selection methods; the one closer to TARGET clusters."""
    runs = {m: HDBSCAN(min_cluster_size=MIN_CLUSTER_SIZE, cluster_selection_method=m, copy=True).fit_predict(points)
            for m in ["eom", "leaf"]}
    chosen = min(runs, key=lambda m: abs(len(set(runs[m]) - {-1}) - TARGET))
    return chosen, runs[chosen], {m: len(set(r) - {-1}) for m, r in runs.items()}


def side_by_side(frame_points, left, right, titles, repos, counter_text, n_frames, azim, path, title):
    """Two spheres turning together; `frame_points(i)` gives the points of frame i (None: they do not move)."""
    # Figure: two 3D axes, dark background, the same limits; one scatter each.
    fig = plt.figure(figsize=(14, 7.4), facecolor="#0b0d12")
    first = frame_points(0)
    axes, scatters = [], []
    for i, (c, t) in enumerate(zip([left, right], titles)):
        ax = fig.add_subplot(1, 2, i + 1, projection="3d", facecolor="#0b0d12")
        scatters.append(ax.scatter(*first.T, s=3, c=c, depthshade=True, linewidths=0))
        ax.set_box_aspect((1, 1, 1))
        ax.set(xlim=(-1.05, 1.05), ylim=(-1.05, 1.05), zlim=(-1.05, 1.05))
        ax.set_axis_off()
        ax.set_title(t, color="#ddd", fontsize=10)
        axes.append(ax)

    # Legend of the repositories and frame counter at the top (a video player covers the bottom), then the title.
    handles = [plt.Line2D([], [], marker="o", ls="", color=PALETTE[i], label=r.split("/")[1]) for i, r in enumerate(repos)]
    fig.legend(handles=handles, loc="upper right", bbox_to_anchor=(0.995, 0.97), labelcolor="#ddd",
               facecolor="#0b0d12", edgecolor="#0b0d12")
    counter = fig.text(0.01, 0.965, "", color="#ddd", fontsize=13, family="monospace")
    fig.suptitle(title, color="#ddd", y=0.925)
    fig.subplots_adjust(0, 0.06, 1, 0.86, wspace=0)

    # Each frame: move the points if they move, the same camera on both spheres, the counter.
    def update(i):
        points = frame_points(i)
        if points is not None:
            for sc in scatters:
                sc._offsets3d = (points[:, 0], points[:, 1], points[:, 2])
        for ax in axes:
            ax.view_init(elev=20, azim=azim(i))
        counter.set_text(counter_text(i))
        return ()

    # MP4 with ffmpeg, otherwise GIF.
    anim = animation.FuncAnimation(fig, update, frames=n_frames, interval=1000 / FPS)
    if shutil.which("ffmpeg"):
        path = path.with_suffix(".mp4")
        anim.save(path, writer=animation.FFMpegWriter(fps=FPS, bitrate=4000), dpi=100)
    else:
        path = path.with_suffix(".gif")
        anim.save(path, writer=animation.PillowWriter(fps=FPS), dpi=70)
    plt.close(fig)
    return path


needs_simulation = pytest.mark.skipif(not (SIM / "trajectory.npy").exists(),
                                      reason="no trajectory: run tests/graph-to-vec/test_0113_full_graph.py")


@needs_simulation
def test_clusters_and_turn():
    OUT.mkdir(parents=True, exist_ok=True)

    # Final positions of the PRs on the sphere (centred on all nodes, as before), clustered.
    trajectory, pr, prs = load()
    p = on_sphere(np.asarray(trajectory[-1]))[pr]
    chosen, labels, counts = cluster(p)
    np.save(OUT / "labels.npy", labels)

    # Per cluster: how many repositories and authors, and the share of the dominant one.
    rows = []
    for c in np.unique(labels[labels >= 0]):
        members = prs[labels == c]
        repo_share = members["repo"].value_counts(normalize=True)
        author_share = members["author"].value_counts(normalize=True)
        rows.append({"cluster": int(c), "size": len(members), "repos": len(repo_share),
                     "top_repo_share": float(repo_share.iloc[0]), "authors": len(author_share),
                     "top_author_share": float(author_share.iloc[0])})
    per = pd.DataFrame(rows)
    per.to_csv(OUT / "clusters.csv", index=False)

    # Summary: clusters mixing repositories (any, and with no repository above 80 %), mixing authors (none above 50 %).
    n = len(per)
    metrics = {"method": chosen, "clusters": counts, "outliers": int((labels < 0).sum()), "prs": int(len(p)),
               "clusters_with_2plus_repos": int((per["repos"] >= 2).sum()),
               "clusters_no_repo_over_80pct": int((per["top_repo_share"] <= 0.8).sum()),
               "prs_in_clusters_no_repo_over_80pct": int(per.loc[per["top_repo_share"] <= 0.8, "size"].sum()),
               "clusters_no_author_over_50pct": int((per["top_author_share"] <= 0.5).sum()),
               "median_top_author_share": round(float(per["top_author_share"].median()), 3),
               "median_top_repo_share": round(float(per["top_repo_share"].median()), 3), "n": n}

    # The side-by-side video: three turns of the settled sphere.
    repos = sorted(prs["repo"].unique(), key=lambda r: -int((prs["repo"] == r).sum()))
    repo_colour = {r: PALETTE[i] for i, r in enumerate(repos)}
    frames = TURNS * FRAMES_PER_TURN
    video = side_by_side(
        lambda i: p if i == 0 else None, colours(labels), [repo_colour[r] for r in prs["repo"]],
        [f"by cluster · HDBSCAN ({chosen}, min {MIN_CLUSTER_SIZE}): {counts[chosen]} clusters, "
         f"{metrics['outliers']} outliers in grey", "by repository"], repos,
        lambda i: f"frame {i:3d} / {frames - 1}   {i / FPS:5.2f} s   turn {i // FRAMES_PER_TURN + 1}/{TURNS}"
                  f"   azimuth {360 * i / FRAMES_PER_TURN % 360:5.1f}°",
        frames, lambda i: 360 * i / FRAMES_PER_TURN, OUT / f"all-links_{len(p)}-prs_final-sphere_3-turns_by-cluster-and-repo",
        f"all {len(p):,} PRs of {', '.join(r.split('/')[1] for r in repos)} · every link type · on the unit sphere")
    metrics["video"] = str(video)

    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print("\n" + json.dumps(metrics))
    assert counts[chosen] > 1 and video.stat().st_size > 0


@needs_simulation
def test_settling_animation():
    OUT.mkdir(parents=True, exist_ok=True)

    # The final clusters (from the test above, or computed again) give the colours of the whole animation.
    trajectory, pr, prs = load()
    labels_file = OUT / "labels.npy"
    labels = np.load(labels_file) if labels_file.exists() else cluster(on_sphere(np.asarray(trajectory[-1]))[pr])[1]
    repos = sorted(prs["repo"].unique(), key=lambda r: -int((prs["repo"] == r).sum()))
    repo_colour = {r: PALETTE[i] for i, r in enumerate(repos)}

    # One frame every SETTLE_EVERY steps; each frame is the PRs of that step, projected on the sphere.
    steps = np.arange(0, STEPS + 1, SETTLE_EVERY)
    video = side_by_side(
        lambda i: on_sphere(np.asarray(trajectory[steps[i]]))[pr], colours(labels), [repo_colour[r] for r in prs["repo"]],
        ["coloured by final cluster", "by repository"], repos,
        lambda i: f"frame {i:3d} / {len(steps) - 1}   step {steps[i]:4d} / {STEPS}",
        len(steps), lambda i: 120 * i / len(steps), OUT / f"all-links_{len(prs)}-prs_settling_steps-0-{STEPS}_by-cluster-and-repo",
        f"how {len(prs):,} PRs settle · projected on the unit sphere at every step shown")

    print("\n" + json.dumps({"video": str(video), "frames": int(len(steps)), "every_steps": SETTLE_EVERY}))
    assert video.stat().st_size > 0
