# Graph-to-Vec — what the preparation notes say

> **Question this doc answers:** what understanding and preparation does the Graph-to-Vec workline start from?
>
> Sources: the author's personal research notes on *Extended Embeddings / SECNA++* (12 notes, written in French on 2026-11-22, not published here), and the founding ChatGPT discussion of 2026-11-30, cleaned and translated in [0000_01_founding-discussion.md](0000_01_founding-discussion.md). This is a summary written for the workline, not a copy. The notes call themselves **hypotheses, not decisions**, and so does this summary.

## In short

SECNA needs a **fingerprint** per atom of information, not specifically a text embedding. A graph of explicit relations (who, where, what with what) carries a proximity that text alone does not show. Graph-to-Vec tests one way to turn such a graph into coordinates: a **physical simulation** (repulsion between all particles, spring-like return forces along relations), whose equilibrium positions in *d* dimensions become node embeddings. The founding discussion narrowed the first experiment to SECNA's own public corpus: one year of `langchain-ai` pull requests, as a graph of PRs, contributors and repositories, with simulation and rendering kept strictly apart.

## 1. Starting point (notes 01, 09)

- **SECNA's principle**: compress a large corpus through fingerprints of its atoms. The semantic embedding is the natural fingerprint for text, but only one case of it.
- **The limit of semantics alone**: two items of the same project, team or case can be far apart in language, and two items with the same wording can belong to unrelated contexts. "Language similarity does not define the relevant proximity for every use."
- **Two ways to enrich the fingerprint, not decided**: concatenate normalised, weighted sub-vectors, or combine distances at clustering time. A third, late fusion of each view's neighbourhoods, is kept as a baseline.
- **Time as another dimension**: e.g. separate two near-identical conversations that belong to two incidents in the same day. The encoding (slices, periodicity, intervals) is open.
- **Wider vision, "SECNA++ / multi-view knowledge maps"**: rather than one composite embedding, build several complementary maps of the same corpus (semantic, organisational, temporal…), share the common preprocessing, and let an agent choose, cross and verify maps against the sources. Maps from independent spaces are aligned through **shared identities** (atoms, clusters), never by overlaying raw coordinates. A map is a navigation aid, not a source of truth.

## 2. Kinds of proximity — not to be confused (notes 01, 04, 08)

A single embedding rarely preserves all of these at once, so the experiment must say which one it targets:

1. **membership / neighbourhood** (homophily): same project, same repository;
2. **structural role** (structural equivalence): two maintainers of unrelated repositories;
3. **path distance**: one hop versus three;
4. **relation type**: does `authored` weigh like `belongs_to`?
5. **trust**: declared versus inferred relations.

## 3. Methods landscape (notes 02, 04)

- **Force / energy / springs**: Fruchterman–Reingold, Kamada–Kawai, ForceAtlas2, **Force2Vec** (explicitly force-directed *embedding* for ML tasks), **SETSe** (node attributes as forces, edge weights as spring stiffness).
- **Spectral** (Laplacian eigenmaps), **stress / MDS** (shortest-path distances), **random walks** (DeepWalk, node2vec), **matrix proximities** (LINE, HOPE, NetMF…), **random projection** (FastRP), **role similarity** (struc2vec, GraphWave), **GNNs** (GraphSAGE, R-GCN), **knowledge-graph embeddings** (TransE, RotatE), **hyperbolic** (Poincaré), **dynamic graphs** (TGAT, TGN).
- *graph2vec* (Narayanan et al., 2017) embeds **whole graphs**; this workline wants **one vector per node**. The workline's name borrows the phrase, not the method.
- These families are not equivalent: grouping them under "physics-inspired" does not mean they optimise the same energy.

## 4. The physical simulation (note 03, founding discussion)

**Idea.** Random initial positions in R^d; springs (stiffness, optional rest length) on related nodes; a repulsion that prevents collapse; let the system evolve; the final positions are the fingerprints. Illustrative energy, not attributed to any paper:

```text
E(X) = Σ_(i,j)∈E k_ij (‖x_i − x_j‖ − l_ij)²  +  λ Σ_(i<j) R(‖x_i − x_j‖)
```

**The author's model** (founding discussion), closer to molecular dynamics than to a layout engine:

- **repulsion is a property of the nodes** ("the force between the objects"): left alone, everything drifts apart;
- **attraction is a return force along the relations**: the *tension* that pulls related objects back together;
- so the weighting that matters is first **intrinsic node properties**, not only edge weights. Three separate knobs were named: a node's **charge** (how strongly it repels, which shapes the equilibrium), a relation's **stiffness** (the return force), and a node's **mass** (inertia, which shapes the dynamics and convergence, not necessarily the final geometry);
- "the principle is the dynamics, that's what's nice": the trajectory matters, not only the end state.

**Node properties from activity history** (founding discussion, with a document-management example in mind): number of reads, distinct readers, frequency and recency of use, frequency of edits, time since last edit. *A document never used is almost dead.* Keep them as **separate properties**, not one "authority" score; much use with little change may mean a pillar, much use with constant change may mean an unstable hot spot. On GitHub, the equivalent signals are PR counts, merges, reviews, recency and churn. The workline's intent adds: **activity is not authority**.

**Risks listed in the notes**: fidelity not guaranteed (an equilibrium is not a definition of "organisational proximity"); **hubs** pulling unrelated groups together; naive repulsion costs **O(N²)** per iteration; local minima and randomness, so compare distances, neighbourhoods and clusters across seeds, not coordinates; behaviour changes as *d* grows (a nice 2D layout says nothing about 64D); disconnected components are placed arbitrarily; symmetric springs lose direction; re-runs can rotate or reflect the space, so movement needs an alignment (Procrustes).

## 5. Evaluation protocol (notes 06, 08)

- **Baselines and comparisons** (B0–B9): semantic only; graph only (shortest paths); force-directed, spectral, node2vec and FastRP at d = 16/32/64; semantic + graph (concatenation, then distance or late fusion); + time; ablations on weights, edge types, trust and hubs.
- **Measures**: clustering against known groups (ARI, NMI, purity); neighbourhoods (precision/recall@k on linked pairs); topological fidelity (geometric versus path distance, sampled); incremental stability (k-NN churn, ARI on unchanged nodes, Procrustes drift); cost (time, peak RAM, scaling in N and |E|); robustness (5–10 seeds, perturbed links, disconnected parts); impact on SECNA's clusters and themes, and its LLM budget.
- **Pitfalls**: **label leakage** (finding a node's repository from a graph that contains `belongs_to` edges proves nothing new: hold relations out); no re-injection of the target into the graph; axes are arbitrary; benchmark the scaling before adopting the method.
- **Short-term priorities in the notes**: P0, define the expected proximity (e.g. ten pairs that must be close and ten that must be apart, with reasons); P1, prototype four methods (spring, spectral, node2vec, FastRP) before any GNN, with Force2Vec and SETSe as scientific comparators; P2, measures and ablations, then fusion with semantics; P3, operational concerns.
- **Status table in the notes**: that force-directed and node-embedding methods exist, and that NetworkX `spring_layout` takes any `dim` and edge weights, is **established**. That the physical placement captures business meaning better than semantics, that 32 or 64 dimensions fit, that typed spring weights suffice, and that a composite fingerprint improves SECNA are **not demonstrated**.

## 6. Open questions carried into the workline (note 08, founding discussion)

1. Should items of the same repository be pulled together even when their topics diverge, or should semantic sub-clusters survive inside it?
2. Is the target geometry **global**, or are good **local neighbours** enough?
3. How does a SECNA atom (a PR) get a vector when the graph also holds contributors and repositories: is the PR a node itself, or an aggregate of its neighbours?
4. Is "reaching equilibrium" enough, or should the energy be designed for a stated proximity?
5. Batch recomputation or incremental updates, and how is stability measured?
6. Do readers / reviewers enter the graph? (Founding discussion: yes, as nodes, with **activity normalised** so that a very active account or a bot does not distort the geometry, and **pseudonymised** so that the map is not a surveillance tool. On a public GitHub corpus the logins are public, but the same caution applies to what is published about individuals.)

## 7. What the founding discussion decided (2026-11-30)

Decisions by the author, distinguished from the assistant's proposals:

- **Corpus**: start from SECNA itself, not from synthetic data. The author stopped a proposed synthetic scenario (100 documents, 10 people, 3 teams) in favour of "we take SECNA". Three months exist; extend to **one year** of pull requests.
- **Graph content**: contributors, repositories, pull requests; **maybe branches**; files are available but "maybe we won't go down to files". The assistant noted that GitHub exposes head and base branches and repositories (so forks are identifiable), and that reviewers, comments and changed files need extra API calls.
- **Work plan**: an intent first; choose a very simple **in-memory** graph; an intent on what goes into the graph; then numerical simulation tests; then a **web-based 3D rendering**, in the spirit of the deck's constellation theme.
- **Simulation and rendering are decoupled**: the simulation produces coordinates; the renderer only shows them. The author refused tool scouting at this stage ("I don't want you to find me things, I want a plan"), so the candidates the assistant named (NetworkX, 3D Force Graph) are **not** selections.
- Result: the intent, commit `8ee11d3`, since folded into the [workline plan](../plan_graph-to-vec.md).

## 8. Literature claims to verify before relying on them

The assistant cited these in the founding discussion; none has been checked for this workline yet:

- ForceAtlas2 (Jacomy et al., 2014) testing no / linear / amplified edge-weight influence, and a mechanism separating authorities from merely well-connected nodes.
- Force2Vec (2020) reporting results comparable or better than random-walk methods on link prediction, node classification and community detection.
- SETSe (Bourne, 2020) evaluated on 500 synthetic graphs and 100 university Facebook networks; encouraging, not always better, slow to converge.
- Google Research, *Learning to Cluster Documents into Workspaces Using Large Scale Activity Logs* (KDD 2020): grouping documents by co-activity rather than content, validated in production.
- Bollen et al., *Clickstream Data Yields High-Resolution Maps of Science* (2009).
- LightGCN (2020): users and items in one bipartite graph; "+16 % relative to NGCF".
- Unnamed 2026 patent-search papers combining text embeddings with citation and inventor graphs.

The notes' bibliography (R01–R21: graph2vec, Fruchterman–Reingold, Kamada–Kawai, ForceAtlas2, Force2Vec, SETSe, NetworkX `spring_layout`, Laplacian eigenmaps, DeepWalk, node2vec, FastRP, Neo4j GDS, GraphSAGE, R-GCN, TransE / RotatE, Poincaré, DySAT and three surveys) was checked on 2026-11-22. Only the references the workline actually uses go into the workline's own [bibliography](0000_03_bibliography.md), not into the talk's [BIBLIO.md](../../../BIBLIO.md).
