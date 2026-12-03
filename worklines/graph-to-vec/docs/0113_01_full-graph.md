# The full graph of the three largest repositories

> **Question this doc answers:** with every link type found so far, on all the PRs of the three largest repositories, do clusters span repositories and authors, and how do the PRs settle?

## Graph

Test: [`tests/graph-to-vec/test_0113_full_graph.py`](../../../tests/graph-to-vec/test_0113_full_graph.py).

- **All the PRs** of `deepagents`, `docs` and `langchain`: 4,927 PRs.
- **Nodes**: 4,927 PRs, 1,015 people, 254 issues, 51 tracker keys and 3 repositories, 6,250 in total. Issues and keys cited by a single PR are dropped, since they attract nothing.
- **Links**: 14,951 springs, one connected piece. Relative stiffnesses as set by Michaël:

| Link | Stiffness | Links in the graph |
|---|---:|---:|
| PR — PR author | 1.0 | 4,925 |
| PR — human co-author | 0.7 | 121 |
| PR — commit author (other than the PR author, after merging identities) | 0.5 | 2,107 |
| PR — LLM co-author | 0 (left out) | — |
| PR — repository | 0.02 | 4,927 |
| PR — GitHub issue cited (citations by bots left out) | 2.0 | 1,330 |
| PR — tracker key cited (without CVE, GHSA, `UTF-8`…) | 3.0 | 447 |
| PR — PR cited (direct) | 3.0 | 2,081 |
| links emitted by a bot PR (issue, key, PR cited) | × 0.1 | — |

- **Identities**: 1,556 commit identities (e-mails) are mapped to a GitHub login. The rule: the PRs whose only commit author is that identity are opened, for at least 80 % of them, by one login.

## Simulation

- **Repulsion in matrix form**: r² = |xᵢ|² + |xⱼ|² − 2 xᵢ·xⱼ, then F = x Σw − w x with w = 1/r³. These are the same forces as before, to 10⁻¹⁴, computed through BLAS in `float32`: 0.40 s per step at 4,927 PRs, against 1.3 s with the per-pair array in `float32` and 3.5 s in `float64`.
- **Mass = sum of a node's stiffnesses** (at least 1). Some people hold hundreds of springs (the largest totals 921). With a unit mass they would oscillate faster than the time step can follow, and the simulation would blow up. Mass changes the dynamics, not the equilibrium.
- 1,500 steps, dt 0.15, damping 0.98, charge on PRs only. **1 passed** in 10 min 10 s, with no divergence.
- **Every step's positions are saved**: 1,501 × 6,250 × 3 in `float32`, 113 MB (`tests/graph-to-vec/data/0113/trajectory.npy`, ignored by Git), plus 20 evenly spaced snapshots (`snapshots_20.npz`).
- The mean radius rises to 58 in the first steps, falls back, then settles slowly around 38 (37 → 38 over the last half). On the unit sphere, directions move by **1.6°** on average over the last 20 % of the steps (p95 4.1°), under the 2° criterion.

## Views

Test: [`tests/graph-to-vec/test_0114_full_graph_views.py`](../../../tests/graph-to-vec/test_0114_full_graph_views.py), from the saved positions only. **2 passed** in 2 min 47 s. Videos in `tests/graph-to-vec/data/0114/`:
- `all-links_4927-prs_final-sphere_3-turns_by-cluster-and-repo.mp4`: 18 s, three turns, coloured by cluster and by repository, with the frame counter and the legend at the top;
- `all-links_4927-prs_settling_steps-0-1500_by-cluster-and-repo.mp4`: 10 s, one frame every 5 steps. The PRs on the sphere, coloured by their final cluster and by repository, with the step shown. It starts from a uniform random sphere. The repositories separate within the first ~100 steps, clusters form by step ~400, and the rest is fine adjustment.

## Clusters

HDBSCAN (`min_cluster_size` 10, outliers kept) on the PRs' final positions on the sphere found **68 clusters** with `leaf` (26 with `eom`), and **3,134 outliers** (64 % of the PRs). Most PRs are single, spread evenly by the repulsion.

| Measure | Every link type, 4,927 PRs (0114) |
|---|---:|
| Clusters | 68 |
| Clusters with PRs from 2+ repositories | **30** (44 %) |
| Clusters where no repository holds more than 80 % | 11 (244 PRs) |
| Clusters where no author holds more than 50 % | **25** (37 %) |
| Median share of a cluster's dominant author | **67 %** |
| Median share of a cluster's dominant repository | 100 % |

For comparison, 0109 (1,000 PRs, author and repository links only) had 17 clusters, 8 of them spanning repositories, with a median dominant-author share of 93 %. The samples differ, so the fair baseline is below.

## Baseline on the same PRs (0115)

Test: [`tests/graph-to-vec/test_0115_baseline_full.py`](../../../tests/graph-to-vec/test_0115_baseline_full.py). The same 4,927 PRs, the same builder, simulation and clustering, but only the links of 0109: PR author 1 and repository 0.02, every other link type at 0. **1 passed** in 10 min 09 s.

| Measure | Baseline: author + repository | Every link type | Effect of the new links |
|---|---:|---:|---|
| Clusters (`leaf`) | 75 | 68 | |
| Outliers | 2,589 | 3,134 | more PRs left single |
| Clusters where no author holds more than 50 % | 16 | **25** | ✅ less author-centred |
| Median share of the dominant author | 83 % | **67 %** | ✅ |
| Clusters with PRs from 2+ repositories | 37 | 30 | ❌ less mixing of repositories |
| Clusters where no repository holds more than 80 % | 20 | 11 | ❌ |
| Median share of the dominant repository | 100 % | 100 % | |

**Reading.**
- The new links (commit authors, co-authors, issues, tracker keys, PR — PR references) **do break the "one cluster = one author" pattern**: the dominant author falls from 83 % to 67 % of a cluster.
- But they **tighten each repository** instead of mixing them. This was foreseeable from 0112:
  - 86 % of the human PR — PR references stay inside a repository (2,698 of 3,136);
  - only 35 issues are cited from several repositories.
- For **multi-repository** clusters, the levers left are the ones not added yet: **path words** (78 % of PRs linked across repositories, topical, pending the non-goal decision) and people working across repositories.
- Limits: one seed per run, and HDBSCAN's choice between `eom` and `leaf` may differ. The differences above are large enough to read, but not tested for robustness.
