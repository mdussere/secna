# The three-month corpus, re-extracted (Step 1.1)

> **Question this doc answers:** what does the re-extracted three-month LangChain corpus contain, does it match the talk's run, and what can the first look build on?

## Run

- Command: `uv run pytest -s tests/secna/test_secna_langchain.py -k extract` (the notebook's extraction cell, unchanged), window 2026-07-23 → 2026-10-23 (end exclusive), organisation `langchain-ai`, run on 2026-12-02.
- First run: failed after 6 min 32 s on 2026-08-14, when GitHub answered with a non-JSON body (most likely a transient HTTP 502; this cell has no retry, unlike `notebook/fetch_corpus.py`). The daily cache kept the 22 days already fetched.
- Second run, same command: **passed**, 22 min 16 s, 92 days cached, peak memory ~600 MB. Output: `tests/secna/data/langchain_2026-07-23_2026-10-23/corpus.parquet` (17 MB, gitignored).
- Result: **12,370 pull requests · 137 repositories · 1,577 authors · 29 columns**. No duplicates, no empty nodes, no day cut at a page boundary.

## It does not match the talk's run

The talk's run (25 October 2026, `presentation/data.js`) had **14,947** pull requests. Today's extraction of the same window returns **2,577 fewer (−17 %)**, with the same 137 repositories.

| Month | Talk's run | Today | Kept |
|---|---:|---:|---:|
| 2026-07 (from the 23rd) | 1,180 | 1,150 | 97 % |
| 2026-08 | 3,984 | 3,480 | 87 % |
| 2026-09 | 5,180 | 4,068 | 79 % |
| 2026-10 (to the 22nd) | 4,603 | 3,672 | 80 % |

| Flag | Talk's run | Today |
|---|---:|---:|
| Bot authors | 4,243 | 4,047 |
| Signed "Made by Open SWE" | 2,979 | 1,360 |

(The talk's days are counted in Paris time, today's in UTC: a few PRs move between neighbouring days, not between months in any amount that matters.)

**Reading.** The loss is not random. It grows with time, and the PRs signed by the Open SWE coding agent account for about two thirds of it (−1,619). The most likely explanation is that pull requests were deleted or hidden on GitHub after the talk: deleted accounts or apps, or clean-ups of agent-opened PRs. That is a hypothesis, not checked. Our side is ruled out as far as we can see: the query and the window are unchanged, and there are no duplicates or truncated days.

**Consequences.**
- The talk's corpus cannot be rebuilt from GitHub any more. Unless a copy of the original cache exists, today's 12,370 PRs become the workline's baseline, with the gap stated.
- The SECNA results of the talk (100 clusters, seven themes, the "unexpected" cluster) were computed on the 14,947. S and E will have to be re-run on today's corpus before any comparison (Step 8).
- The candidate signal "PRs signed by Open SWE" (8.2) is now less than half its original size.

## What the corpus offers for the first look (no extra API call)

| Column | Filled | Distinct | Use |
|---|---:|---:|---|
| `repo` | 100 % | 137 | link PR → repository |
| `author`, `author_bot` | 100 % | 1,577 | link PR → author; bot flag (4,047 bot PRs; 3 with no author) |
| `labels` | 69 % | 185 labels | link PR → label; 2.2 labels per PR on average, up to 20 |
| `targetBranch` | 100 % | 220 | link PR → target branch; mostly `main` (9,819) or `master` (1,515), plus release branches |
| `state`, `draft` | 100 % | 3, 2 | node property: merged 8,294 · closed 3,218 · open 858 |
| `createdAt`, `updatedAt`, `mergedAt`, `closedAt`, `age_days` | 67–100 % | — | node properties (time stays out of the vectors) |
| `additions`, `deletions`, `fileCount`, `commitCount`, `userNotesCount` | 100 % | — | node properties: size and activity of a PR |
| `title`, `description` | 100 % | — | text: **not** in the graph (S only) |
| `iid`, `webUrl` | 100 % | — | identifiers |
| `type`, `stage`, `group`, `section`, `priority`, `workflow`, `category`, `subtype` | 0 % | — | GitLab scoped labels: empty on GitHub |

**Shape of the bipartite links.**
- A repository has a median of 4 distinct authors.
- An author works in 1.57 repositories on average, and 288 authors work in more than one. These are the bridges between repositories, the most interesting part of the PR–author–repository picture.
- A few accounts span up to 106 repositories: hubs, mostly bots, to handle explicitly.
