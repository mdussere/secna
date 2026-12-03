# First look — one repository, a first physical simulation in 3D (Steps 1.2–1.5)

> **Question this doc answers:** does the simplest physical model (equal springs, charge on PRs only) hold a shape, at what cost, and what does the first picture say about links?

## Setup

- Test: [`tests/graph-to-vec/test_0102_first_look.py`](../../../tests/graph-to-vec/test_0102_first_look.py), run with `uv run pytest -s tests/graph-to-vec/test_0102_first_look.py`. Outputs (interactive HTML, PNG, metrics) are written to `tests/graph-to-vec/data/0102/`, which Git ignores.
- Corpus: the re-extracted three months ([0101_01](0101_01_corpus-extraction.md)), one repository only, `langchain-ai/langchain` (1,442 PRs, 468 authors). A random sample of *n* PRs, seed 0.
- Graph: NetworkX in memory.
  - Nodes: the PRs, their authors and the repository, typed by `kind`.
  - Links: PR — author and PR — repository.
- Model (Michaël, 2026-12-02):
  - the same spring on every link (stiffness *k* = 1, rest length 0);
  - **only PRs carry a charge** (*q* = 1) and repel each other, with a softened Coulomb force; authors and the repository are held by their springs only;
  - unit mass, damped velocity (*dt* = 0.05, damping 0.9), 1,500 steps, random start, seed 0.
- Hand-written NumPy simulation, about 25 lines. NetworkX's `spring_layout` charges every node alike, so it does not fit the model.
- Rendering: Plotly (interactive 3D HTML, one colour per kind of node) and a Matplotlib PNG from three angles.
- Shape criteria, checked by the test over the last 20 % of the steps:
  - the mean radius changes by less than 1 %;
  - the mean spring length changes by less than 1 %;
  - all coordinates stay finite.

## Results

| PRs | Nodes (PR / author / repo) | Time | ms per step | Peak memory | Mean radius | Radius change, last 20 % | Spring change, last 20 % |
|---:|---|---:|---:|---:|---:|---:|---:|
| 100 | 100 / 65 / 1 | 1.7 s | 1.1 | 1 MB | 3.4 | −0.06 % | −0.02 % |
| 500 | 500 / 227 / 1 | 31 s | 20.6 | 17 MB | 6.1 | −0.04 % | −0.02 % |
| 1,000 | 1,000 / 362 / 1 | 120 s | 80.2 | 65 MB | 7.6 | −0.06 % | −0.02 % |

All three pass: **it does not explode, and the springs hold a shape.**

Two adjustments were made on the way, both on the 100-PR run, and both kept for every size:
- the time step went from 0.02 to 0.05, because at 0.02 the system was still settling after 1,500 steps;
- the shape criterion moved from the maximum radius to the mean radius, because the maximum follows a single dangling author.

## Cost: quadratic, as expected

- Time per step grows with an exponent of **1.8** from 100 to 500 PRs, and **2.0** from 500 to 1,000. Memory grows ×4 when *n* doubles. Both come from the PR–PR repulsion, computed for every pair.
- Extrapolated with the same direct method and 1,500 steps:
  - **5,000 PRs**: about 2 s per step, roughly 50 min, ~1.6 GB;
  - **12,370 PRs** (the three months): about 12 s per step, roughly 5 h, ~10 GB;
  - **one year**: out of reach.
- Within Michaël's limit (no run over 2–3 minutes), **1,000 PRs is the ceiling of the direct method**. Beyond it, the repulsion needs an approximation (Barnes–Hut, a distance cut-off, or sampling), or fewer steps. This is the first limitation for the ramp-up log (Step 2).

## What the picture shows

- A **uniform ball**, with the repository at its centre. Its radius grows slowly with *n* (3.4 → 6.1 → 7.6, close to *n*^1/3 for a charged cloud held by one centre).
- **No visible structure.** With one repository, the graph is a star: every PR is pulled to the same centre and pushed equally by all the others. Most authors have a single PR in the sample and sit on it, often towards the outside of the ball. Authors with many PRs, bots in particular, are pulled to the barycentre of their PRs, near the centre.

## What it says about links

- The PR — repository link is a **hub**: inside one repository it carries no information, and it pulls everything to one point. It will only separate things across several repositories.
- The PR — author link only structures the picture when authors have several PRs. In a 100-PR sample most do not; at 1,000 PRs it starts to matter, but the repository hub still dominates.
- First criteria for **a good link**:
  - it must connect PRs to one another through nodes shared by **a few** of them, rather than by **all** of them;
  - its hubs (the repository, bots) need a weaker spring, or must be left out.

## Where the authors sit (checked on the 500-PR run)

The first picture seemed to put the authors outside. In fact:
- the 166 authors out of 227 who have a single PR in the sample sit **on** that PR (median distance 0.013): a dangling node with a zero rest length lands exactly on its neighbour;
- the authors with 5 PRs or more sit **inside** (median radius 5.4, against 6.2 for the PRs): they are at the barycentre of their PRs, which their springs pull together;
- the PRs held only by the repository spring are pushed to the outer shell.

The picture made it worse: it drew the authors larger and over the PRs. From 0103 on, authors are drawn at the same size and first.

## Second move: without the repository node (0103)

Test: [`tests/graph-to-vec/test_0103_without_repo.py`](../../../tests/graph-to-vec/test_0103_without_repo.py), with the same sample, model and simulation, and PR — author links only.

- 100 PRs: **the shape no longer holds**, and the test fails on it, as expected:
  - the graph falls into **65 islands**, one per author (the largest has 17 nodes);
  - the islands repel and nothing binds them: the mean radius goes from 3.4 to 13 and still grows by 8 % over the last 20 % of the steps;
  - the kinetic energy is about 150 times higher than with the repository.
- But **structure appears**: the PRs of one author gather around them, which the repository was flattening.
- 500 and 1,000 were not run: the result would be the same, only thinner.

To hold the islands, a force must bind them. The options:
1. a weak gravity towards the centre;
2. the repository back, with a **much weaker spring** (for example *k* = 0.01). Physically this is the same as a gravity towards a point, but expressed in the graph, and it generalises to several repositories as several weak centres;
3. only the largest connected component (17 nodes out of 165 here).

Recommended: 2.

## Third move: the repository back, with a scaled-down spring (0104)

Test: [`tests/graph-to-vec/test_0104_weak_repo.py`](../../../tests/graph-to-vec/test_0104_weak_repo.py).

- Rule (Michaël): the PR — repository spring is scaled by the ratio between an average author's number of PRs and the repository's, so that the repository pulls the whole like one average author: `k_repo = K × mean PRs per author / PRs in the repository`. This gives 0.015 at 100 PRs, 0.0044 at 500 and 0.0028 at 1,000. PR — author springs keep K = 1. Only PRs carry a charge.
- With 0102's integration (*dt* 0.05, damping 0.9), the cloud was still creeping out after 1,500 steps. The equilibrium is far out (radius ~ (*n* / *k*_repo)^1/3) and the weak spring is slow, so the 0.9 damping held it back. With **dt 0.15 and damping 0.98** it settles in the same 1,500 steps, so at the same cost.
- **3 passed** in 2 min 31 s: radius 13.8, 36.6 and 53.2 at 100, 500 and 1,000 PRs, stable to 0.3 % over the last 20 % of the steps.

## Fourth move: projected on the unit sphere (0105)

Test: [`tests/graph-to-vec/test_0105_sphere.py`](../../../tests/graph-to-vec/test_0105_sphere.py).

- Michaël: the graph vectors will be **normalised one by one**, as embeddings are. Only each node's direction from the centre matters, so the cloud may keep expanding. After a fixed number of steps (1,500), each position is centred on the barycentre and projected on the sphere of radius 1, then drawn.
- New shape criterion: the mean angle by which directions move between 80 % and 100 % of the steps must stay under 2°. The radius is measured, no longer constrained.
- Both graphs (without the repository, as in 0103, and with the scaled-down spring, as in 0104), same sample, dt 0.15, damping 0.98. **6 passed** in 4 min 47 s.

| Graph | PRs | Islands | Mean radius | Radius change, last 20 % | Direction change, mean | Direction change, p95 |
|---|---:|---:|---:|---:|---:|---:|
| without repository | 100 | 65 | 54 | +5.4 % | 0.36° | 0.78° |
| without repository | 500 | 227 | 100 | +5.1 % | 0.34° | 0.72° |
| without repository | 1,000 | 362 | 133 | +4.7 % | 0.27° | 0.62° |
| scaled-down repository spring | 100 | 1 | 13.8 | −0.1 % | 1.03° | 2.22° |
| scaled-down repository spring | 500 | 1 | 36.6 | −0.0 % | 0.73° | 1.68° |
| scaled-down repository spring | 1,000 | 1 | 53.2 | −0.3 % | 1.14° | 2.33° |

**Reading.**
- Without the repository, the cloud keeps expanding (about +5 % over the last 20 % of the steps), yet on the sphere **directions are the most stable** (≈ 0.3°). The expansion is close to a homothety: islands move away from the centre along their own direction.
- With the repository, the radius is stable, but directions still move by about 1°: the clusters keep slowly rearranging around the centre.
- On the sphere without the repository, the picture is fairly uniform, with small dense spots, one per prolific author.
- With the repository, one **large dense patch** stands out: the PRs of the main bot (dependabot, 144 of the 1,000 PRs), pulled together by their shared author. The repository node itself projects onto the sphere, off the barycentre, which means little: it is a centre, not a point of the map.
- The PNGs do not sort points by depth (Matplotlib); the HTML files are the ones to inspect.

## Fifth move: a rotating view, PRs only (0106)

Test: [`tests/graph-to-vec/test_0106_rotation.py`](../../../tests/graph-to-vec/test_0106_rotation.py).

- About the earlier PNGs: their three panels show **one geometry from three camera angles** (elevation 20°, azimuth 30° and 120°; then elevation 80°). Matplotlib 3D sorts whole groups of points by their mean depth, not each point, so the authors' group could be drawn over the PRs as a block. That is what made the middle panel orange: a rendering artefact.
- Michaël asked for a camera turning around the settled geometry, with the PRs only. The input is 0105's scaled-down repository spring at 1,000 PRs, projected on the unit sphere. The output is a 6-second MP4 (180 frames at 30 fps, 1.7 MB) with depth shading, in `tests/graph-to-vec/data/0106/`. **1 passed** in 2 min 06 s, of which about 2 min is the simulation.
- The coordinates are saved (`weak_repo_1000.npz`: node ids and positions), so that later pictures do not re-run the simulation. This is a first, informal step towards the coordinate contract (Step 5.2).
- What the turn shows:
  - a sphere of PRs dotted with **small disc-shaped clusters**, one per author with several PRs;
  - the main bot's PRs form a **wide, diffuse patch** when they face the camera;
  - most of the sphere is single PRs, spread evenly by the repulsion.

## Sixth move: HDBSCAN clusters, coloured, in the rotating view (0107)

Test: [`tests/graph-to-vec/test_0107_clusters.py`](../../../tests/graph-to-vec/test_0107_clusters.py), on 0106's saved coordinates (1,000 PRs on the unit sphere). **1 passed** in 11 s, with no new simulation.

- Michaël's settings: HDBSCAN with `min_cluster_size` 10, aiming at about a hundred clusters. Outliers are left as outliers and drawn in grey. Clusters are coloured with an 8-colour palette, in round robin from the largest to the smallest. The rotating MP4 is in `tests/graph-to-vec/data/0107/`.
- Both of HDBSCAN's selection methods were run:
  - `eom`: **16 clusters**, 344 outliers, largest cluster 204 PRs;
  - `leaf`: **18 clusters**, 503 outliers, largest 101. This one, closer to a hundred, is drawn.
- **Far from a hundred, and for a clear reason: in this geometry, a cluster is an author.**
  - The dominant author holds a median 73 % of each cluster.
  - Only 12 authors have 10 PRs or more in the sample.
  - Who the outliers are: 179 are single-PR authors, 181 come from authors with 2–4 PRs (below `min_cluster_size`), 36 from authors with 5–9 PRs, and 107 from authors with 10+ PRs, mostly the main bot's diffuse patch.
- So, with PR — author links only (plus the weak repository centre), the graph geometry **encodes authorship and little else**. A hundred clusters of 10+ PRs would need links that connect PRs of *different* authors (labels, shared files, reviewers, several repositories), or a larger sample.

## Seventh and eighth moves: three repositories (0109, 0110)

Tests: [`test_0109_three_repos.py`](../../../tests/graph-to-vec/test_0109_three_repos.py) (simulation, clustering, videos) and [`test_0110_side_by_side.py`](../../../tests/graph-to-vec/test_0110_side_by_side.py) (the two colourings side by side, from 0109's saved coordinates).

- Input (Michaël): the **1,000 most recent PRs** of the three repositories with the most PRs. That is 440 from `docs`, 314 from `deepagents` and 246 from `langchain`, with 187 authors. The limit is 1,000 in total, not per repository, which would take about nine times longer.
- Same model as 0104–0107, with one scaled-down spring per repository (Michaël's rule): 0.012 for `docs`, 0.017 for `deepagents`, 0.022 for `langchain`. Fixed 1,500 steps, projection on the unit sphere, HDBSCAN with `min_cluster_size` 10 and outliers kept. **1 passed** in 2 min 21 s, while the Git extraction was running alongside.
- Directions move by 1.2° on average over the last 20 % of the steps.
- HDBSCAN finds 15 clusters with `eom` and **17 with `leaf`**, with 314 outliers.
- The dominant repository holds a median 100 % of a cluster, and the dominant author a median 93 %. But the median hides the mixed clusters: **8 of the 17 clusters span several repositories**. Each time, one author who works in several repositories pulls their PRs together, and the author spring wins over the weak repository springs. The largest mixed cluster has 164 PRs (91 from `langchain`, 66 from `deepagents`), 93 % of them from one bot. In this sample, 20 authors work in at least two of the three repositories.
- The side-by-side video (0110) shows two spheres turning in sync, three turns in 18 s, with clusters on the left and repositories on the right. **The three repositories occupy distinct regions of the sphere**, and the clusters sit inside them. 1 passed in 1 min 09 s.
- Reading: with PR — author and weak PR — repository springs, the geometry separates **repositories** at large scale and **authors** inside them. **Authors who work across repositories make bicoloured clusters** that sit between the regions. Michaël saw one at frame 60 of the side-by-side video.
- 0111 ([`test_0111_frame_counter.py`](../../../tests/graph-to-vec/test_0111_frame_counter.py)) is 0110's video with a frame counter (frame, time, turn, azimuth), so that a view can be named by its frame. 1 passed in 1 min 12 s.

## Next moves (proposals, to decide)

1. Several repositories, still under ~1,000 PRs (for example a few repositories that share authors), to see whether repositories separate and authors form bridges.
2. Weaken or remove the repository spring, or bots, inside one repository, to see whether authors alone give structure.
3. An approximate repulsion, before going beyond ~1,000 PRs.
