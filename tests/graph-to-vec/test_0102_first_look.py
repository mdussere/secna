"""Step 1.2–1.4 — first look: a PR graph of one repository, a first physical simulation in 3D.

Nodes: pull requests, their authors, their repository (`kind`). Links: PR — author, PR — repository,
all the same spring (stiffness K, rest length 0). Only the PRs carry a charge and repel each other
(Coulomb); authors and the repository are held by their springs only. Unit mass, damped velocity.

Progressive sizes on one repository: 100 PRs, then 500, then 1,000 if the previous size took under a
minute. No run may last more than 2–3 minutes. Outputs (HTML, PNG, metrics) in data/0102/.

  uv run pytest -s tests/graph-to-vec/test_0102_first_look.py
"""

import json
import pathlib
import time
import tracemalloc

import matplotlib
import networkx as nx
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pytest

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

CORPUS = pathlib.Path(__file__).parents[1] / "secna/data/langchain_2026-07-23_2026-10-23/corpus.parquet"
OUT = pathlib.Path(__file__).parent / "data/0102"
REPO = "langchain-ai/langchain"
K, Q, DT, DAMPING, STEPS, SEED = 1.0, 1.0, 0.05, 0.9, 1500, 0
COLOURS = {"pr": "#4C9BE8", "author": "#F2A541", "repo": "#E8505B"}
SIZES = [100, 500, 1000]
timings = {}  # n → seconds, to stop the ladder when a size gets slow


def build_graph(n):
    # A random sample of n PRs of the repository (fixed seed: the same sample at every run).
    df = pd.read_parquet(CORPUS, columns=["repo", "iid", "author"])
    df = df[df["repo"] == REPO].sample(n=n, random_state=SEED)

    # One node for the repository, typed by `kind`.
    G = nx.Graph()
    G.add_node(f"repo:{REPO}", kind="repo")

    # Each PR: a node, a link to the repository, and a link to its author when the author is known.
    for pr in df.itertuples():
        p = f"pr:{pr.repo}#{pr.iid}"
        G.add_node(p, kind="pr")
        G.add_edge(p, f"repo:{pr.repo}")
        if pr.author:
            G.add_node(f"user:{pr.author}", kind="author")
            G.add_edge(p, f"user:{pr.author}")
    return G


def simulate(G, steps=STEPS, k=K, q=Q, dt=DT, damping=DAMPING, seed=SEED, budget=150.0):
    # Index the nodes; edges as pairs of indexes; the charged nodes (PRs only).
    nodes = list(G)
    idx = {node: i for i, node in enumerate(nodes)}
    E = np.array([(idx[a], idx[b]) for a, b in G.edges])
    charged = np.array([G.nodes[node]["kind"] == "pr" for node in nodes])

    # Random start in 3D (fixed seed), at rest.
    x = np.random.default_rng(seed).normal(size=(len(nodes), 3))
    v = np.zeros_like(x)
    history, start = [], time.perf_counter()

    for _ in range(steps):
        F = np.zeros_like(x)

        # Springs: each link pulls its two ends together, -k·d on one end and +k·d on the other.
        d = x[E[:, 0]] - x[E[:, 1]]
        np.add.at(F, E[:, 0], -k * d)
        np.add.at(F, E[:, 1], k * d)

        # Repulsion between PRs only: Coulomb, softened so that two very close PRs do not blow up.
        c = x[charged]
        diff = c[:, None] - c[None]
        r2 = (diff ** 2).sum(-1) + 1e-2
        F[charged] += q * (diff / r2[..., None] ** 1.5).sum(1)

        # Unit mass: damped velocity, then position.
        v = (v + dt * F) * damping
        x += dt * v

        # Record the mean radius, the kinetic energy and the mean spring length, to judge the shape.
        history.append((np.linalg.norm(x - x.mean(0), axis=1).mean(), 0.5 * (v ** 2).sum(),
                        np.linalg.norm(d, axis=1).mean()))

        # Stop if the run exceeds its time budget (the test then fails on the number of steps).
        if time.perf_counter() - start > budget:
            break
    return nodes, x, np.array(history)


def draw(G, nodes, x, n):
    kinds = np.array([G.nodes[node]["kind"] for node in nodes])
    idx = {node: i for i, node in enumerate(nodes)}

    # Interactive view (Plotly): the links as faint lines (None breaks the line between two links)…
    ex, ey, ez = [], [], []
    for a, b in G.edges:
        for axis, acc in zip(range(3), (ex, ey, ez)):
            acc += [x[idx[a], axis], x[idx[b], axis], None]
    traces = [go.Scatter3d(x=ex, y=ey, z=ez, mode="lines", line=dict(color="#555", width=1), opacity=0.25,
                           hoverinfo="none", name="links")]

    # …then one coloured trace per kind of node, the node's name shown on hover.
    for kind, colour in COLOURS.items():
        m = kinds == kind
        traces.append(go.Scatter3d(x=x[m, 0], y=x[m, 1], z=x[m, 2], mode="markers", name=f"{kind} ({m.sum()})",
                                   text=[nodes[i] for i in np.flatnonzero(m)], hoverinfo="text",
                                   marker=dict(size={"pr": 2, "author": 4, "repo": 10}[kind], color=colour)))

    # Dark background, no axes, written as a standalone HTML page.
    fig = go.Figure(traces)
    fig.update_layout(title=f"{REPO} · {n} PRs", paper_bgcolor="#0b0d12", font_color="#ddd",
                      scene=dict(xaxis_visible=False, yaxis_visible=False, zaxis_visible=False, bgcolor="#0b0d12"))
    fig.write_html(OUT / f"first_look_{n}.html", include_plotlyjs="cdn")

    # Static view (Matplotlib): the same geometry from three camera angles, side by side.
    fig2 = plt.figure(figsize=(12, 4), facecolor="#0b0d12")
    for i, (elev, azim) in enumerate([(20, 30), (20, 120), (80, 0)]):
        ax = fig2.add_subplot(1, 3, i + 1, projection="3d", facecolor="#0b0d12")
        for kind, colour in COLOURS.items():
            m = kinds == kind
            ax.scatter(*x[m].T, s={"pr": 2, "author": 8, "repo": 60}[kind], c=colour, label=kind, depthshade=False)
        ax.view_init(elev, azim)
        ax.set_axis_off()

    # One legend for the three panels, a title, then the PNG.
    fig2.legend(*fig2.axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, labelcolor="#ddd",
                facecolor="#0b0d12", edgecolor="#0b0d12")
    fig2.suptitle(f"{REPO} · {n} PRs", color="#ddd")
    fig2.savefig(OUT / f"first_look_{n}.png", dpi=110)
    plt.close(fig2)


@pytest.mark.skipif(not CORPUS.exists(), reason="no corpus: run tests/secna/test_secna_langchain.py -k extract")
@pytest.mark.parametrize("n", SIZES)
def test_first_look(n):
    # The size ladder: skip this size if the previous one took over a minute.
    smaller = [s for s in SIZES if s < n]
    if smaller and timings.get(smaller[-1], 0) > 60:
        pytest.skip(f"{smaller[-1]} PRs took over a minute: stop the ladder here")
    OUT.mkdir(parents=True, exist_ok=True)

    # Build the graph and check its nodes: n PRs and one repository.
    G = build_graph(n)
    kinds = pd.Series(nx.get_node_attributes(G, "kind")).value_counts().to_dict()
    assert kinds["pr"] == n and kinds["repo"] == 1

    # Simulate, measuring the time and the peak memory.
    tracemalloc.start()
    t0 = time.perf_counter()
    nodes, x, h = simulate(G)
    seconds = time.perf_counter() - t0
    peak = tracemalloc.get_traced_memory()[1] / 1e6
    tracemalloc.stop()
    timings[n] = seconds

    # Draw the result (HTML and PNG).
    draw(G, nodes, x, n)

    # Metrics: cost, and how much the radius and the springs still change over the last 20 % of the steps.
    radius, kinetic, spring = h[:, 0], h[:, 1], h[:, 2]
    tail = slice(int(len(h) * 0.8), None)
    metrics = {"n_prs": n, "nodes": kinds, "edges": G.number_of_edges(), "steps": len(h),
               "seconds": round(seconds, 2), "ms_per_step": round(1000 * seconds / len(h), 2),
               "peak_mb": round(peak, 1), "radius_mean_final": round(radius[-1], 3),
               "radius_growth_tail": round(radius[-1] / radius[tail][0] - 1, 4),
               "kinetic_final": float(f"{kinetic[-1]:.3g}"), "spring_mean_final": round(spring[-1], 3),
               "spring_change_tail": round(spring[-1] / spring[tail][0] - 1, 4)}
    (OUT / f"metrics_{n}.json").write_text(json.dumps(metrics, indent=2))
    print("\n" + json.dumps(metrics))

    # The shape criteria: all steps done, finite positions, radius and springs stable to 1 %.
    assert len(h) == STEPS, "time budget hit before the end of the simulation"
    assert np.isfinite(x).all(), "the simulation diverged"
    assert abs(metrics["radius_growth_tail"]) < 0.01, "still expanding: it does not hold a shape"
    assert abs(metrics["spring_change_tail"]) < 0.01, "springs still changing length"
