# Intent — Graph-to-Vec

## Objective
Extend SECNA with a reproducible experiment turning GitHub activity graphs into geometric embeddings through numerical force simulation, without using text semantics in the initial graph geometry. Compare against SECNA's existing semantic map rather than replacing it.

## Plan
1. Reuse the existing LangChain pull-request extraction and cache; extend from three months to one year, using date windows and respecting API limits. Begin with the existing corpus to validate the pipeline.
2. Choose a simple in-memory graph representation. Candidate: NetworkX MultiDiGraph with typed nodes/edges; no external database. Benchmark memory and runtime before committing to it.
3. Define a separate graph-schema intent: PRs, contributors, repositories first; source/target branches, reviewers, comments and changed files as optional enrichment. Distinguish missing metadata from zero activity. Use stable IDs, timestamps, typed edges and raw activity counters. Keep bots identifiable. Node activity (contributions, reviews, changes) is separate from edge weights; popularity is not automatically authority.
4. Define simulation tests: uniform baseline, weighted edges, intrinsic node charge/repulsion and inertial mass independently; test convergence, sensitivity, reproducibility, neighborhood quality and scalability. Mass alone need not change equilibrium. Begin in 3D; explore higher-dimensional embeddings separately. Compare semantic vs graph neighborhoods, using held-out interactions where appropriate. Use sparse edges and approximate repulsion for larger graphs; avoid assuming all-pairs simulation scales to a year of data.
5. Build an interactive web-based 3D constellation viewer consistent with SECNA's existing presentation. Candidate: 3d-force-graph (Three.js/WebGL), https://vasturiano.github.io/3d-force-graph/ ; demo https://vasturiano.github.io/3d-force-graph/example/large-graph/ . Dark background, luminous particles, optional links, colors by node type, configurable node size by measured activity, camera orbit/zoom, selection and neighborhood inspection. Show numerical simulation evolution with pause/replay and time snapshots. Separate numerical simulation from renderer: export node IDs, coordinates and optional snapshots as JSON; disable renderer's own forces when showing precomputed coordinates. Use progressive filtering/aggregation for large graphs. A 3D projection of higher-dimensional embeddings must be explicitly labeled as a projection. Render and simulation are separate deliverables.

## Deliverables
Graph schema intent; extraction and graph construction notebook/tests; numerical simulation benchmark; standalone HTML/WebGL viewer; reproducible comparison with SECNA baseline. No production service, external graph database or LLM required for initial graph simulation.

## Status
Planning only. Tool choices are provisional; no implementation or benchmark results yet.
