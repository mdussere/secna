"""Step 1 — the full graph of the three largest repositories, every link type, every position recorded.

Michaël, 2026-12-02: all the PRs of the three repositories with the most PRs (deepagents, docs, langchain: 4,927),
with every link type found so far, each with a fixed relative stiffness (his values):

  PR — PR author          1.0     PR — repository             0.02
  PR — human co-author    0.7     PR — GitHub issue cited     2.0   (citations by bots left out: artefacts)
  PR — commit author      0.5     PR — tracker key cited      3.0   (ABC-123, without CVE/GHSA/UTF-8…)
  PR — LLM co-author      0       PR — PR cited (direct)      3.0
  links emitted by a bot PR (issue, tracker key, PR cited): × 0.1

People are merged across identities: a commit e-mail is mapped to a GitHub login when the PRs that have it as their
only commit author are opened by that login (0112's data). Only PRs carry a charge.

Two changes to the simulation, neither of which moves the equilibrium:
  - repulsion in matrix form, r² = |xi|² + |xj|² − 2 xi·xj and F = x Σw − w x with w = 1/r³: the same forces as
    before to 1e-14, through BLAS, in float32, ~0.4 s per step at 4,927 PRs instead of 1.3–3.5 s;
  - each node's mass is the sum of its stiffnesses (at least 1): hubs with hundreds of springs would otherwise
    oscillate faster than the time step allows and blow up. Mass changes the dynamics, not the equilibrium.

1,500 steps (~10 min). Every step's positions are saved (float32), for an animation of how the PRs settle.

  uv run pytest -s tests/graph-to-vec/test_0113_full_graph.py
"""

import json
import pathlib
import re
import time
from collections import Counter, defaultdict

import networkx as nx
import numpy as np
import pandas as pd
import pytest

from git_metadata import META
from test_0102_first_look import CORPUS, SEED
from test_0112_cross_repo_properties import families, load

OUT = pathlib.Path(__file__).parent / "data/0113"
PR_NUMBERS = pathlib.Path(__file__).parents[2] / "worklines/graph-to-vec/data/pr_numbers.json"
N_REPOS, STEPS, DT, DAMPING, Q = 3, 1500, 0.15, 0.98, 1.0
K_LINK = {"author": 1.0, "coauthor": 0.7, "commit_author": 0.5, "coauthor_llm": 0.0,
          "repo": 0.02, "issue": 2.0, "ticket": 3.0, "pr": 3.0}
BOT_FACTOR = 0.1
LLM = re.compile(r"claude|anthropic|copilot|cursor|codex|openai|chatgpt|gemini|devin|aider|codeium|windsurf|sweep"
                 r"|open.?swe|\bbot\b|\[bot\]", re.I)
NOT_TICKETS = re.compile(r"^(CVE|GHSA|UTF|GPT|ISO|RFC|SHA|PEP|ES|TLS|HTTP|ECMA|X)-")


def identity_map(df):
    """Commit identity → GitHub login, learnt from the PRs (any repository) whose only commit author is one identity."""
    # Count, for each commit identity, the logins of the PRs it is the only commit author of (bots aside).
    votes = defaultdict(Counter)
    for author, commits, bot in zip(df["author"], df["commit_authors"], df["author_bot"]):
        if isinstance(author, str) and not bot and len(commits) == 1:
            votes[commits[0]][f"login:{author.lower()}"] += 1

    # Keep a mapping only when one login holds at least 80 % of the votes.
    mapping = {}
    for identity, logins in votes.items():
        login, n = logins.most_common(1)[0]
        if n / sum(logins.values()) >= 0.8:
            mapping[identity] = login
    return mapping


def build_graph(n_repos=N_REPOS):
    # Every PR with its metadata (0112's loader), and its references and tracker keys.
    df = load()
    fam = families(df)
    repos = df["repo"].value_counts().index[:n_repos].tolist()
    keep = df.index[df["repo"].isin(repos)].to_numpy()

    # Identities merged across the whole corpus; every PR number of each repository (to tell issues from PRs).
    ids = identity_map(df)
    pulls = {r: set(v) for r, v in json.loads(PR_NUMBERS.read_text()).items()}
    pr_id = {f"{df.at[i, 'repo'].lower()}#{df.at[i, 'iid']}": f"pr:{df.at[i, 'repo']}#{df.at[i, 'iid']}" for i in keep}

    G = nx.Graph(repos=repos)
    counts = Counter()

    def link(a, b, kind, k):
        # Add a spring; when two link types join the same pair, the stiffnesses add up.
        if k <= 0 or a == b:
            return
        if G.has_edge(a, b):
            G.edges[a, b]["k"] += k
        else:
            G.add_edge(a, b, k=k, kind=kind)
        counts[kind] += 1

    for i in keep:
        repo, bot = df.at[i, "repo"], bool(df.at[i, "author_bot"])
        p = pr_id[f"{repo.lower()}#{df.at[i, 'iid']}"]
        G.add_node(p, kind="pr", repo=repo, bot=bot)

        # The repository.
        G.add_node(f"repo:{repo}", kind="repo", repo=repo)
        link(p, f"repo:{repo}", "repo", K_LINK["repo"])

        # People: the PR's author, then its commit authors and its co-authors, merged to logins where known.
        author = f"login:{df.at[i, 'author'].lower()}" if isinstance(df.at[i, "author"], str) else None
        if author:
            G.add_node(author, kind="person")
            link(p, author, "author", K_LINK["author"])
        for c in df.at[i, "commit_authors"]:
            c = ids.get(c, c)
            if c != author:
                G.add_node(c, kind="person")
                link(p, c, "commit_author", K_LINK["commit_author"])
        for c in df.at[i, "coauthors"]:
            kind = "coauthor_llm" if LLM.search(c) else "coauthor"
            c = ids.get(c, c)
            if c != author and K_LINK[kind] > 0:
                G.add_node(c, kind="person")
                link(p, c, kind, K_LINK[kind])

        # References: a PR of the sample is a direct PR — PR link; a number that is not a PR is an issue.
        factor = BOT_FACTOR if bot else 1.0
        for t in fam["references"][i]:
            target_repo, number = t.rsplit("#", 1)
            if t in pr_id:
                link(p, pr_id[t], "pr", K_LINK["pr"] * factor)
            elif target_repo in pulls and int(number) not in pulls[target_repo] and not bot:
                G.add_node(f"issue:{t}", kind="issue")
                link(p, f"issue:{t}", "issue", K_LINK["issue"])

        # Tracker keys, without security advisories and false positives.
        for key in fam["tracker"][i]:
            if not NOT_TICKETS.match(key):
                G.add_node(f"ticket:{key}", kind="ticket")
                link(p, f"ticket:{key}", "ticket", K_LINK["ticket"] * factor)

    # Issues and tickets cited by a single PR attract nothing: drop them (they would only float around their PR).
    lone = [v for v, kind in G.nodes(data="kind") if kind in ("issue", "ticket") and G.degree(v) < 2]
    G.remove_nodes_from(lone)
    G.graph["link_counts"] = dict(counts)
    G.graph["identities_merged"] = len(ids)
    return G


def simulate(G, steps=STEPS, q=Q, dt=DT, damping=DAMPING, seed=SEED, budget=1500.0):
    """Every step's positions (float32). Matrix-form repulsion between PRs; mass = sum of a node's stiffnesses."""
    # Index the nodes; edges with their stiffness; the charged nodes (PRs only).
    nodes = list(G)
    idx = {node: i for i, node in enumerate(nodes)}
    E = np.array([(idx[a], idx[b]) for a, b in G.edges])
    k = np.array([G.edges[e]["k"] for e in G.edges], dtype=np.float32)[:, None]
    charged = np.array([G.nodes[node]["kind"] == "pr" for node in nodes])

    # Mass: the sum of each node's stiffnesses, at least 1 (keeps hubs within what the time step can follow).
    mass = np.ones(len(nodes), dtype=np.float32)
    np.add.at(mass, E[:, 0], k[:, 0])
    np.add.at(mass, E[:, 1], k[:, 0])
    mass = np.maximum(mass - 1, 1)[:, None]

    # Random start in 3D (fixed seed), at rest; room for every step's positions.
    x = np.random.default_rng(seed).normal(size=(len(nodes), 3)).astype(np.float32)
    v = np.zeros_like(x)
    trajectory = np.empty((steps + 1, len(nodes), 3), dtype=np.float32)
    trajectory[0] = x
    start = time.perf_counter()

    for step in range(steps):
        F = np.zeros_like(x)

        # Springs, each with its own stiffness.
        d = x[E[:, 0]] - x[E[:, 1]]
        np.add.at(F, E[:, 0], -k * d)
        np.add.at(F, E[:, 1], k * d)

        # Repulsion between PRs, in matrix form (softened Coulomb, the same forces as 0102–0109).
        c = x[charged]
        sq = (c * c).sum(1)
        r2 = sq[:, None] + sq[None] - 2 * (c @ c.T) + np.float32(1e-2)
        np.maximum(r2, np.float32(1e-2), out=r2)
        w = r2 ** np.float32(-1.5)
        F[charged] += q * (c * w.sum(1)[:, None] - w @ c)

        # Damped velocity (acceleration = force / mass), then position; record the step.
        v = (v + dt * F / mass) * damping
        x += dt * v
        trajectory[step + 1] = x

        # A run over its time budget is an error, not a silent stop.
        if time.perf_counter() - start > budget:
            raise TimeoutError(f"over {budget:.0f} s at step {step}")
    return nodes, trajectory


def on_sphere(x):
    """Centre on the barycentre, then normalise each position to length 1."""
    c = x - x.mean(0)
    return c / np.linalg.norm(c, axis=1, keepdims=True)


@pytest.mark.skipif(not any(META.glob("*.parquet")), reason="no metadata: run tests/graph-to-vec/git_metadata.py")
@pytest.mark.skipif(not CORPUS.exists(), reason="no corpus: run tests/secna/test_secna_langchain.py -k extract")
def test_full_graph():
    OUT.mkdir(parents=True, exist_ok=True)

    # Build the graph and describe it.
    t0 = time.perf_counter()
    G = build_graph()
    kinds = pd.Series(nx.get_node_attributes(G, "kind")).value_counts().to_dict()
    build_s = time.perf_counter() - t0
    assert kinds["pr"] == 4927 and kinds["repo"] == N_REPOS

    # Simulate, recording every step.
    t0 = time.perf_counter()
    nodes, trajectory = simulate(G)
    sim_s = time.perf_counter() - t0
    assert np.isfinite(trajectory).all(), "the simulation diverged"

    # Save: every step's positions, the nodes and their attributes, twenty evenly spaced snapshots.
    np.save(OUT / "trajectory.npy", trajectory)
    attrs = pd.DataFrame([{"node": n, **G.nodes[n]} for n in nodes])
    attrs.to_parquet(OUT / "nodes.parquet", index=False)
    marks = np.linspace(0, STEPS, 20).round().astype(int)
    np.savez(OUT / "snapshots_20.npz", steps=marks, x=trajectory[marks], nodes=np.array(nodes))

    # How the cloud and the directions settle: mean radius, and the angle directions move over the last 20 %.
    pr = attrs["kind"].eq("pr").to_numpy()
    radius = [float(np.linalg.norm(t - t.mean(0), axis=1).mean()) for t in trajectory[marks]]
    u_mid, u_end = on_sphere(trajectory[int(STEPS * 0.8)])[pr], on_sphere(trajectory[-1])[pr]
    angle = np.degrees(np.arccos(np.clip((u_mid * u_end).sum(1), -1, 1)))

    metrics = {"nodes": kinds, "edges": G.number_of_edges(), "link_counts": G.graph["link_counts"],
               "identities_merged": G.graph["identities_merged"], "connected_components": nx.number_connected_components(G),
               "build_s": round(build_s, 1), "simulation_s": round(sim_s, 1), "steps": STEPS,
               "ms_per_step": round(1000 * sim_s / STEPS, 1), "trajectory_mb": round(trajectory.nbytes / 1e6),
               "radius_at_snapshots": [round(r, 2) for r in radius],
               "angle_tail_mean_deg": round(float(angle.mean()), 3), "angle_tail_p95_deg": round(float(np.percentile(angle, 95)), 3)}
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print("\n" + json.dumps(metrics))

    # On the sphere, directions must have settled (radius may keep growing).
    assert metrics["angle_tail_mean_deg"] < 2.0, "directions still moving: no stable picture on the sphere"
