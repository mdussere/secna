"""Step 1 — first look, fourth move: project on the unit sphere, then draw.

Michaël, 2026-12-02: the graph vectors will be normalised one by one, as embeddings are, so what matters is
each node's *direction* from the centre, not its distance. The cloud may keep expanding ("the universe is
expanding"); after a fixed number of steps, each position is centred and projected on the sphere of radius 1.
The shape criterion becomes angular: between 80 % and 100 % of the steps, directions must barely move.

Two graphs on the same sample as 0102–0104: without the repository node (0103, which spreads without end) and
with the repository spring scaled down to an average author's (0104). Same springs, charge on PRs only.

  uv run pytest -s tests/graph-to-vec/test_0105_sphere.py
"""

import json
import pathlib
import time

import networkx as nx
import numpy as np
import pandas as pd
import pytest

import test_0103_without_repo
import test_0104_weak_repo
from test_0102_first_look import CORPUS, K, Q, REPO, SEED, STEPS
from test_0104_weak_repo import draw

OUT = pathlib.Path(__file__).parent / "data/0105"
DT, DAMPING = 0.15, 0.98
GRAPHS = {"without_repo": test_0103_without_repo.build_graph, "weak_repo": test_0104_weak_repo.build_graph}
SIZES = [100, 500, 1000]
timings = {}


def simulate(G, steps=STEPS, q=Q, dt=DT, damping=DAMPING, seed=SEED, snapshot=0.8, budget=150.0):
    """0104's simulation (one stiffness per edge, default K), returning the positions at `snapshot` and at the end."""
    # Index the nodes; edges with their stiffness (K when the edge has none); the charged nodes (PRs only).
    nodes = list(G)
    idx = {node: i for i, node in enumerate(nodes)}
    E = np.array([(idx[a], idx[b]) for a, b in G.edges])
    k = np.array([G.edges[e].get("k", K) for e in G.edges])[:, None]
    charged = np.array([G.nodes[node]["kind"] == "pr" for node in nodes])

    # Random start in 3D (fixed seed), at rest.
    x = np.random.default_rng(seed).normal(size=(len(nodes), 3))
    v = np.zeros_like(x)
    start, mid = time.perf_counter(), None

    for step in range(steps):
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

        # Keep a copy of the positions at `snapshot` (80 % of the steps), to measure how directions still move.
        if step + 1 == int(steps * snapshot):
            mid = x.copy()

        # A run over its time budget is an error, not a silent stop.
        if time.perf_counter() - start > budget:
            raise TimeoutError(f"over {budget:.0f} s at step {step}")
    return nodes, mid, x


def on_sphere(x):
    """Centre on the barycentre, then normalise each position to length 1."""
    c = x - x.mean(0)
    return c / np.linalg.norm(c, axis=1, keepdims=True)


@pytest.mark.skipif(not CORPUS.exists(), reason="no corpus: run tests/secna/test_secna_langchain.py -k extract")
@pytest.mark.parametrize("n", SIZES)
@pytest.mark.parametrize("graph", list(GRAPHS))
def test_sphere(graph, n):
    # The size ladder, per graph: skip this size if the previous one took over a minute.
    smaller = [s for s in SIZES if s < n]
    if smaller and timings.get((graph, smaller[-1]), 0) > 60:
        pytest.skip(f"{smaller[-1]} PRs took over a minute: stop the ladder here")
    OUT.mkdir(parents=True, exist_ok=True)

    # Build the graph (without the repository, or with its scaled-down spring) and simulate a fixed number of steps.
    G = GRAPHS[graph](n)
    kinds = pd.Series(nx.get_node_attributes(G, "kind")).value_counts().to_dict()
    t0 = time.perf_counter()
    nodes, mid, x = simulate(G)
    timings[(graph, n)] = seconds = time.perf_counter() - t0

    # Project both snapshots on the unit sphere; how far each direction moved between 80 % and 100 % of the steps.
    u_mid, u = on_sphere(mid), on_sphere(x)
    angles = np.degrees(np.arccos(np.clip((u_mid * u).sum(1), -1, 1)))

    # The radius is only measured: it may keep growing.
    radius_mid, radius = (np.linalg.norm(p - p.mean(0), axis=1).mean() for p in (mid, x))

    # Draw the projection on the sphere.
    draw(G, nodes, u, OUT / f"sphere_{graph}_{n}", f"{REPO} · {graph.replace('_', ' ')} · on the unit sphere · {n} PRs")

    # Metrics.
    metrics = {"graph": graph, "n_prs": n, "nodes": kinds, "components": nx.number_connected_components(G),
               "steps": STEPS, "seconds": round(seconds, 2), "radius_mean_final": round(radius, 2),
               "radius_growth_tail": round(radius / radius_mid - 1, 4),
               "angle_tail_mean_deg": round(angles.mean(), 3), "angle_tail_p95_deg": round(np.percentile(angles, 95), 3)}
    (OUT / f"metrics_{graph}_{n}.json").write_text(json.dumps(metrics, indent=2))
    print("\n" + json.dumps(metrics))

    # The angular criterion: directions move by less than 2° on average.
    assert np.isfinite(x).all(), "the simulation diverged numerically"
    assert metrics["angle_tail_mean_deg"] < 2.0, "directions still moving: no stable picture on the sphere"
