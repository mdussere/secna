"""Step 1 — first look, fifth move: a rotating view of the settled geometry, PRs only.

The three-panel PNGs of 0102–0105 show one geometry from three camera angles, and Matplotlib sorts whole groups
(authors, PRs) by depth rather than each point, so one group can hide the other. Here (Michaël, 2026-12-02): the
settled geometry of 0105's "scaled-down repository spring" graph at 1,000 PRs, projected on the unit sphere,
PRs only, filmed by a camera turning 360° around it. The coordinates are saved, so the picture can be redrawn
without running the simulation again.

  uv run pytest -s tests/graph-to-vec/test_0106_rotation.py
"""

import json
import pathlib
import shutil

import matplotlib
import numpy as np
import pytest

from test_0102_first_look import COLOURS, CORPUS, REPO
from test_0104_weak_repo import build_graph
from test_0105_sphere import on_sphere, simulate

matplotlib.use("Agg")
import matplotlib.animation as animation  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

OUT = pathlib.Path(__file__).parent / "data/0106"
N, FRAMES, FPS = 1000, 180, 30  # a 6-second turn


@pytest.mark.skipif(not CORPUS.exists(), reason="no corpus: run tests/secna/test_secna_langchain.py -k extract")
def test_rotation():
    OUT.mkdir(parents=True, exist_ok=True)

    # The settled geometry: reloaded from the saved coordinates, or simulated once (~2 min) and saved.
    coords = OUT / f"weak_repo_{N}.npz"
    G = build_graph(N)
    if coords.exists():
        saved = np.load(coords, allow_pickle=False)
        nodes, x = list(saved["nodes"]), saved["x"]
    else:
        nodes, _, x = simulate(G)
        np.savez(coords, nodes=np.array(nodes), x=x)
    assert len(nodes) == G.number_of_nodes()

    # Project on the unit sphere and keep the PRs only.
    u = on_sphere(x)
    pr = np.array([G.nodes[node]["kind"] == "pr" for node in nodes])
    p = u[pr]
    assert len(p) == N and np.allclose(np.linalg.norm(p, axis=1), 1)

    # One scatter for all the PRs (a single group, so depth shading only, no block sorting), on a dark background.
    fig = plt.figure(figsize=(7, 7), facecolor="#0b0d12")
    ax = fig.add_subplot(projection="3d", facecolor="#0b0d12")
    ax.scatter(*p.T, s=6, c=COLOURS["pr"], depthshade=True, linewidths=0)
    ax.set_box_aspect((1, 1, 1))
    lim = 1.05
    ax.set(xlim=(-lim, lim), ylim=(-lim, lim), zlim=(-lim, lim))
    ax.set_axis_off()
    fig.suptitle(f"{REPO} · {N} PRs · on the unit sphere", color="#ddd")
    fig.subplots_adjust(0, 0, 1, 0.95)

    # Each frame turns the camera: one full turn over FRAMES frames.
    def turn(i):
        ax.view_init(elev=20, azim=360 * i / FRAMES)
        return ()

    # Write an MP4 with ffmpeg when it is installed, otherwise a GIF.
    anim = animation.FuncAnimation(fig, turn, frames=FRAMES, interval=1000 / FPS)
    if shutil.which("ffmpeg"):
        video = OUT / f"rotation_weak_repo_{N}.mp4"
        anim.save(video, writer=animation.FFMpegWriter(fps=FPS, bitrate=2400), dpi=110)
    else:
        video = OUT / f"rotation_weak_repo_{N}.gif"
        anim.save(video, writer=animation.PillowWriter(fps=FPS), dpi=80)
    plt.close(fig)

    # The video exists and is not empty.
    assert video.exists() and video.stat().st_size > 0
    print("\n" + json.dumps({"video": str(video), "frames": FRAMES, "fps": FPS, "prs": int(len(p)),
                             "size_kb": video.stat().st_size // 1024}))
