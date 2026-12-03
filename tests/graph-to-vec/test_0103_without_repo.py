"""Step 1 — first look, second move: the same repository, without the repository node.

Inside one repository, the PR — repository link pulls every PR to one centre and carries no information
(0102, docs/0105_01_first-look.md). Here the graph keeps only PR — author links: same springs, charge on
PRs only, same simulation as 0102. Without the repository, the graph falls apart into one island per
author; the test measures whether it still holds a shape.

  uv run pytest -s tests/graph-to-vec/test_0103_without_repo.py
"""

import json
import pathlib
import time

import matplotlib
import networkx as nx
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pytest

from test_0102_first_look import COLOURS, CORPUS, REPO, SEED, STEPS, simulate

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = pathlib.Path(__file__).parent / "data/0103"
SIZES = [100, 500, 1000]
timings = {}


def build_graph(n):
    # The same sample as 0102 (same repository, same seed).
    df = pd.read_parquet(CORPUS, columns=["repo", "iid", "author"])
    df = df[df["repo"] == REPO].sample(n=n, random_state=SEED)

    # PRs and their authors only: no repository node this time.
    G = nx.Graph()
    for pr in df.itertuples():
        p = f"pr:{pr.repo}#{pr.iid}"
        G.add_node(p, kind="pr")
        if pr.author:
            G.add_node(f"user:{pr.author}", kind="author")
            G.add_edge(p, f"user:{pr.author}")
    return G


def draw(G, nodes, x, n):
    kinds = np.array([G.nodes[node]["kind"] for node in nodes])
    idx = {node: i for i, node in enumerate(nodes)}

    # Interactive view (Plotly): the PR — author links as lines (None breaks the line between two links).
    ex, ey, ez = [], [], []
    for a, b in G.edges:
        for axis, acc in zip(range(3), (ex, ey, ez)):
            acc += [x[idx[a], axis], x[idx[b], axis], None]
    traces = [go.Scatter3d(x=ex, y=ey, z=ez, mode="lines", line=dict(color="#888", width=1), opacity=0.4,
                           hoverinfo="none", name="links")]

    # One trace per kind, every kind at the same small size, so that authors no longer hide their PRs.
    for kind in ["pr", "author"]:
        m = kinds == kind
        traces.append(go.Scatter3d(x=x[m, 0], y=x[m, 1], z=x[m, 2], mode="markers", name=f"{kind} ({m.sum()})",
                                   text=[nodes[i] for i in np.flatnonzero(m)], hoverinfo="text",
                                   marker=dict(size=3, color=COLOURS[kind])))

    # Dark background, no axes, written as a standalone HTML page.
    fig = go.Figure(traces)
    fig.update_layout(title=f"{REPO} without its repository node · {n} PRs", paper_bgcolor="#0b0d12",
                      font_color="#ddd",
                      scene=dict(xaxis_visible=False, yaxis_visible=False, zaxis_visible=False, bgcolor="#0b0d12"))
    fig.write_html(OUT / f"without_repo_{n}.html", include_plotlyjs="cdn")

    # Static view (Matplotlib): the same geometry from three camera angles; authors drawn first.
    fig2 = plt.figure(figsize=(12, 4), facecolor="#0b0d12")
    for i, (elev, azim) in enumerate([(20, 30), (20, 120), (80, 0)]):
        ax = fig2.add_subplot(1, 3, i + 1, projection="3d", facecolor="#0b0d12")
        for kind in ["author", "pr"]:
            m = kinds == kind
            ax.scatter(*x[m].T, s=4, c=COLOURS[kind], label=kind, depthshade=False)
        ax.view_init(elev, azim)
        ax.set_axis_off()

    # One legend for the three panels, a title, then the PNG.
    fig2.legend(*fig2.axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, labelcolor="#ddd",
                facecolor="#0b0d12", edgecolor="#0b0d12")
    fig2.suptitle(f"{REPO} without its repository node · {n} PRs", color="#ddd")
    fig2.savefig(OUT / f"without_repo_{n}.png", dpi=110)
    plt.close(fig2)


@pytest.mark.skipif(not CORPUS.exists(), reason="no corpus: run tests/secna/test_secna_langchain.py -k extract")
@pytest.mark.parametrize("n", SIZES)
def test_without_repo(n):
    # The size ladder: skip this size if the previous one took over a minute.
    smaller = [s for s in SIZES if s < n]
    if smaller and timings.get(smaller[-1], 0) > 60:
        pytest.skip(f"{smaller[-1]} PRs took over a minute: stop the ladder here")
    OUT.mkdir(parents=True, exist_ok=True)

    # Build the graph; count its connected components (one island per author, expected).
    G = build_graph(n)
    kinds = pd.Series(nx.get_node_attributes(G, "kind")).value_counts().to_dict()
    sizes = sorted((len(c) for c in nx.connected_components(G)), reverse=True)

    # Simulate with 0102's simulation, then draw.
    t0 = time.perf_counter()
    nodes, x, h = simulate(G)
    timings[n] = seconds = time.perf_counter() - t0
    draw(G, nodes, x, n)

    # Metrics: how much the radius still grows over the last 20 % of the steps.
    radius, kinetic, spring = h[:, 0], h[:, 1], h[:, 2]
    tail = slice(int(len(h) * 0.8), None)
    metrics = {"n_prs": n, "nodes": kinds, "edges": G.number_of_edges(), "components": len(sizes),
               "largest_component": sizes[0], "steps": len(h), "seconds": round(seconds, 2),
               "radius_mean_final": round(radius[-1], 3), "radius_growth_tail": round(radius[-1] / radius[tail][0] - 1, 4),
               "kinetic_final": float(f"{kinetic[-1]:.3g}"), "spring_mean_final": round(spring[-1], 4)}
    (OUT / f"metrics_{n}.json").write_text(json.dumps(metrics, indent=2))
    print("\n" + json.dumps(metrics))

    # The shape criteria of 0102 (expected to fail here: nothing binds the islands).
    assert len(h) == STEPS, "time budget hit before the end of the simulation"
    assert np.isfinite(x).all(), "the simulation diverged"
    assert abs(metrics["radius_growth_tail"]) < 0.01, "still expanding: it does not hold a shape"
