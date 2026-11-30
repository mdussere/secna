# Intent — Graph-to-Vec

## Objective
Extend SECNA with an experiment converting GitHub activity graphs into geometric embeddings through numerical simulation. Use real data from the existing SECNA LangChain pull-request corpus. The graph geometry is independent of textual semantics; compare it with the existing semantic geometry later.

## Work plan

### 1. Data and graph implementation
- Reuse the SECNA notebook, extraction and cache. Validate on the existing three-month corpus, then extend to one year of pull requests.
- Choose a simple, lightweight, in-memory graph implementation, suitable for local experiments and reproducible notebooks. Evaluate simplicity, memory and scale before selecting a technology. No external graph database or service required.

### 2. Graph schema intent
- Write a dedicated intent defining what enters the graph and why, before implementing the schema.
- Initial scope: pull requests, contributors and repositories; evaluate branches, reviewers and changed files as additional entities or relations. Distinguish source/target branches and repository identity.
- Define typed relations, stable identifiers, timestamps and measurable intrinsic node properties derived from activity history. Keep node properties distinct from edge weights. Do not assume that activity is equivalent to authority.
- Document extraction costs, missing data and bot handling. Decide scope incrementally rather than enriching everything upfront.

### 3. Numerical simulation intent and experiments
- Define a standalone numerical simulation consuming the graph and producing coordinates for each node. Investigate repulsion between particles and attraction/restoring forces along relations, with configurable intrinsic node properties and link properties.
- Start with a uniform baseline, then isolate the influence of intrinsic node properties and edge weights; measure convergence, sensitivity, repeatability, computational cost and neighborhood quality. Treat inertial mass and equilibrium-changing properties separately.
- Begin with small real subsets, then scale to the full corpus. Decide dimensionality and numerical methods during this stage; support higher-dimensional embeddings as a research direction.
- Define a reproducible output contract containing stable node IDs, coordinates, dimensionality, parameters, and optional iteration/time snapshots. Keep coordinates as an independent artifact usable by downstream analysis or rendering.

### 4. Independent web-based 3D rendering intent
- Design a separate browser-based interactive 3D viewer inspired by the existing SECNA constellation presentation: dark background, luminous particles, optional edges, camera navigation and node inspection.
- The viewer consumes exported coordinates and metadata. It must not calculate, alter or impose its own graph layout or physical forces. Optional animation replays coordinates produced by the numerical simulation; it is not a second simulation.
- Provide a clearly identified projection when displaying higher-dimensional coordinates in 3D. Explore filtering and aggregation for larger datasets.
- Select rendering technology only when this intent is developed.

### 5. Evaluation and synthesis
- Compare the graph geometry against the existing SECNA semantic geometry, including neighborhoods and emerging communities; investigate what each reveals independently.
- Record experimental results and limitations. Preserve the ability to reproduce each run and render the same coordinates independently.

## Deliverables
Separate intents for graph schema, numerical experiments and rendering; a reproducible data extraction and graph pipeline; numerical simulation with exported coordinates; independent web-based 3D viewer; experimental report.

## Status and scope
Planning only. No technology selection, implementation, extraction run, simulation or benchmark is authorized by this plan alone. The simulation and the renderer are independent components connected only by the coordinate and metadata contract.
