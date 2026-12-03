"""Step 1 — first look, third move: the repository back, with a spring scaled down to an author's.

0102: one repository node with the same spring as the authors pulls every PR to one centre (a uniform ball).
0103: without it, the graph falls into one island per author and spreads without end.
Here (Michaël, 2026-12-02): the PR — repository spring is scaled by the ratio between an average author's
number of PRs and the repository's, so that the repository pulls the whole like one average author:

    k_repo = K × (mean PRs per author) / (PRs in the repository)

PR — author springs keep K. Only PRs carry a charge. Same sample, seed and steps as 0102; a larger time step
and lighter damping (dt 0.15, damping 0.98), since the weak spring makes the dynamics slower.

  uv run pytest -s tests/graph-to-vec/test_0104_weak_repo.py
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

from test_0102_first_look import COLOURS, CORPUS, K, Q, REPO, SEED, STEPS

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = pathlib.Path(__file__).parent / "data/0104"
# The weak spring puts the equilibrium far out (radius ~ (n / k_repo)^1/3) and slows the dynamics: with 0102's
# dt 0.05 and damping 0.9 the cloud is still creeping out after 1,500 steps. Same number of steps, so same cost.
DT, DAMPING = 0.15, 0.98
SIZES = [100, 500, 1000]
timings = {}


def build_graph(n):
    # The same sample as 0102 and 0103 (same repository, same seed).
    df = pd.read_parquet(CORPUS, columns=["repo", "iid", "author"])
    df = df[df["repo"] == REPO].sample(n=n, random_state=SEED)

    # The repository node.
    G = nx.Graph()
    repo = f"repo:{REPO}"
    G.add_node(repo, kind="repo")

    # Each PR: linked to the repository (stiffness set below, once the ratio is known) and to its author (K).
    for pr in df.itertuples():
        p = f"pr:{pr.repo}#{pr.iid}"
        G.add_node(p, kind="pr")
        G.add_edge(p, repo, k=None)
        if pr.author:
            G.add_node(f"user:{pr.author}", kind="author")
            G.add_edge(p, f"user:{pr.author}", k=K)

    # Michaël's rule: the repository spring is K × (mean PRs per author) / (PRs in the repository),
    # so that the repository pulls the whole like one average author.
    authors = [a for a, kind in G.nodes(data="kind") if kind == "author"]
    k_repo = K * np.mean([G.degree(a) for a in authors]) / G.degree(repo)
    nx.set_edge_attributes(G, {(p, repo): k_repo for p in G[repo]}, "k")
    G.graph["k_repo"] = k_repo
    return G


def simulate(G, steps=STEPS, q=Q, dt=DT, damping=DAMPING, seed=SEED, budget=150.0):
    """0102's simulation, with one stiffness per edge (edge attribute `k`)."""
    # Index the nodes; edges as pairs of indexes, with their stiffness; the charged nodes (PRs only).
    nodes = list(G)
    idx = {node: i for i, node in enumerate(nodes)}
    E = np.array([(idx[a], idx[b]) for a, b in G.edges])
    k = np.array([G.edges[e]["k"] for e in G.edges])[:, None]
    charged = np.array([G.nodes[node]["kind"] == "pr" for node in nodes])

    # Random start in 3D (fixed seed), at rest.
    x = np.random.default_rng(seed).normal(size=(len(nodes), 3))
    v = np.zeros_like(x)
    history, start = [], time.perf_counter()

    for _ in range(steps):
        F = np.zeros_like(x)

        # Springs, each with its own stiffness.
        d = x[E[:, 0]] - x[E[:, 1]]
        np.add.at(F, E[:, 0], -k * d)
        np.add.at(F, E[:, 1], k * d)

        # Repulsion between PRs only (softened Coulomb).
        c = x[charged]
        diff = c[:, None] - c[None]
        r2 = (diff ** 2).sum(-1) + 1e-2
        F[charged] += q * (diff / r2[..., None] ** 1.5).sum(1)

        # Unit mass: damped velocity, then position.
        v = (v + dt * F) * damping
        x += dt * v

        # Mean radius, kinetic energy, mean spring length.
        history.append((np.linalg.norm(x - x.mean(0), axis=1).mean(), 0.5 * (v ** 2).sum(),
                        np.linalg.norm(d, axis=1).mean()))

        # Stop if the run exceeds its time budget.
        if time.perf_counter() - start > budget:
            break
    return nodes, x, np.array(history)


def draw(G, nodes, x, path, title):
    """Plotly HTML (path.html) and a three-angle PNG (path.png); every kind at the same size."""
    kinds = np.array([G.nodes[node]["kind"] for node in nodes])
    idx = {node: i for i, node in enumerate(nodes)}

    # PR — author links as lines; the repository's spokes are left out, they would hide everything.
    ex, ey, ez = [], [], []
    for a, b in G.edges:
        if "repo" in (G.nodes[a]["kind"], G.nodes[b]["kind"]):
            continue
        for axis, acc in zip(range(3), (ex, ey, ez)):
            acc += [x[idx[a], axis], x[idx[b], axis], None]
    traces = [go.Scatter3d(x=ex, y=ey, z=ez, mode="lines", line=dict(color="#888", width=1), opacity=0.4,
                           hoverinfo="none", name="PR — author links")]

    # One trace per kind; the repository larger.
    for kind in ["pr", "author", "repo"]:
        m = kinds == kind
        traces.append(go.Scatter3d(x=x[m, 0], y=x[m, 1], z=x[m, 2], mode="markers", name=f"{kind} ({m.sum()})",
                                   text=[nodes[i] for i in np.flatnonzero(m)], hoverinfo="text",
                                   marker=dict(size=8 if kind == "repo" else 3, color=COLOURS[kind])))

    # Dark background, no axes, standalone HTML.
    fig = go.Figure(traces)
    fig.update_layout(title=title, paper_bgcolor="#0b0d12", font_color="#ddd",
                      scene=dict(xaxis_visible=False, yaxis_visible=False, zaxis_visible=False, bgcolor="#0b0d12"))
    fig.write_html(path.with_suffix(".html"), include_plotlyjs="cdn")

    # Static view: three camera angles of the same geometry.
    fig2 = plt.figure(figsize=(12, 4), facecolor="#0b0d12")
    for i, (elev, azim) in enumerate([(20, 30), (20, 120), (80, 0)]):
        ax = fig2.add_subplot(1, 3, i + 1, projection="3d", facecolor="#0b0d12")
        for kind in ["author", "pr", "repo"]:
            m = kinds == kind
            ax.scatter(*x[m].T, s=40 if kind == "repo" else 4, c=COLOURS[kind], label=kind, depthshade=False)
        ax.view_init(elev, azim)
        ax.set_axis_off()

    # Legend, title, PNG.
    fig2.legend(*fig2.axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, labelcolor="#ddd",
                facecolor="#0b0d12", edgecolor="#0b0d12")
    fig2.suptitle(title, color="#ddd")
    fig2.savefig(path.with_suffix(".png"), dpi=110)
    plt.close(fig2)


@pytest.mark.skipif(not CORPUS.exists(), reason="no corpus: run tests/secna/test_secna_langchain.py -k extract")
@pytest.mark.parametrize("n", SIZES)
def test_weak_repo(n):
    # The size ladder: skip this size if the previous one took over a minute.
    smaller = [s for s in SIZES if s < n]
    if smaller and timings.get(smaller[-1], 0) > 60:
        pytest.skip(f"{smaller[-1]} PRs took over a minute: stop the ladder here")
    OUT.mkdir(parents=True, exist_ok=True)

    # Build the graph: with the repository back, it is one connected piece.
    G = build_graph(n)
    kinds = pd.Series(nx.get_node_attributes(G, "kind")).value_counts().to_dict()
    assert nx.is_connected(G)

    # Simulate, then draw.
    t0 = time.perf_counter()
    nodes, x, h = simulate(G)
    timings[n] = seconds = time.perf_counter() - t0
    draw(G, nodes, x, OUT / f"weak_repo_{n}", f"{REPO} · repository spring ×{G.graph['k_repo']:.3f} · {n} PRs")

    # Metrics: cost, and how much the radius and the springs still change over the last 20 % of the steps.
    radius, kinetic, spring = h[:, 0], h[:, 1], h[:, 2]
    tail = slice(int(len(h) * 0.8), None)
    metrics = {"n_prs": n, "nodes": kinds, "edges": G.number_of_edges(), "k_repo": round(G.graph["k_repo"], 4),
               "steps": len(h), "seconds": round(seconds, 2), "radius_mean_final": round(radius[-1], 3),
               "radius_growth_tail": round(radius[-1] / radius[tail][0] - 1, 4),
               "kinetic_final": float(f"{kinetic[-1]:.3g}"), "spring_mean_final": round(spring[-1], 3),
               "spring_change_tail": round(spring[-1] / spring[tail][0] - 1, 4)}
    (OUT / f"metrics_{n}.json").write_text(json.dumps(metrics, indent=2))
    print("\n" + json.dumps(metrics))

    # The shape criteria of 0102.
    assert len(h) == STEPS, "time budget hit before the end of the simulation"
    assert np.isfinite(x).all(), "the simulation diverged"
    assert abs(metrics["radius_growth_tail"]) < 0.01, "still expanding: it does not hold a shape"
    assert abs(metrics["spring_change_tail"]) < 0.01, "springs still changing length"
