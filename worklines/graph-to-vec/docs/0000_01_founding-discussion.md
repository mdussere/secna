# Founding discussion — from SECNA's ideas to the Graph-to-Vec workline

## Summary

In a voice conversation with ChatGPT, Michaël picks up his Graph-to-Vec notes: turning a graph into coordinates through a physical simulation. He moves the weighting from the links to intrinsic node properties drawn from activity history, then cuts a proposed synthetic scenario short. The experiment will run on SECNA's own corpus, one year of pull requests, with simulation and rendering kept apart. The conversation ends with the workline's intent committed (`8ee11d3`).

## Detailed summary

**Starting point**
- The ideas notes (*Extended Embeddings / SECNA++*) already proposed simulating attraction and repulsion between nodes, with the equilibrium coordinates as an embedding, and Force2Vec as the closest reference. Still open: the right "organisational distance", and stability when the graph changes.

**Weighting**
- Michaël asks whether existing methods weight their inputs, since "not every documentary reference has the same weight". The assistant answers with edge weights (NetworkX `spring_layout`, ForceAtlas2) and summarises what ForceAtlas2, Force2Vec and SETSe tested.
- Asked why usefulness for document search is not demonstrated, the assistant answers that these papers target graph tasks, not end-user relevance. It points to positive results from combining graphs and text in patent search.

**Michaël's model: properties of the nodes, and the dynamics**
- The weighting he means is in the **nodes**, not only the links. Repulsion is the force between objects: left alone, they drift apart. Attraction is the **tension** force that pulls them back, "close to molecular physics".
- The assistant names three separate knobs: a node's charge (shapes the equilibrium), a link's stiffness, and a node's mass (shapes the dynamics). Michaël: "the principle is the dynamics, that's what's nice."
- Intrinsic properties should come from **history**. A much-read document is an authority; a much-edited one may be less so if it is unstable. "A document that is never used is almost dead."
- The assistant proposes keeping reads, distinct readers, recency, edit frequency and time since the last edit as separate properties, rather than a single authority score.

**Readers in the graph**
- Michaël asks whether readers should enter the graph. The assistant answers yes, as a heterogeneous graph (document–document, reader–document, reader–reader). Reader activity would be normalised, so that a very active account or an automated agent does not distort the geometry, and readers pseudonymised, so that the map does not become a surveillance tool. Michaël: "I'm not against that."
- The assistant cites related work on usage-based document maps: Google's activity-log workspaces (KDD 2020), clickstream maps of science (2009) and LightGCN. It says it has not found the exact combination proposed. These claims are unverified.

**Decision: start from SECNA**
- Michaël stops a proposed synthetic scenario (100 documents, 10 people, 3 teams) in favour of SECNA's real corpus: three months already fetched, extend to **one year**, and build a **graph from the pull requests**.
- Entities: contributors, repositories, maybe branches; files exist, but "maybe we won't go down to files". The assistant notes that a PR exposes its head and base branches and repositories (forks are identifiable), and that reviewers, comments and changed files need extra API calls.

**Plan and constraints**
- Michaël sets the work plan:
  1. write an intent;
  2. choose a very simple in-memory graph;
  3. write an intent on what goes into the graph;
  4. run numerical simulation tests;
  5. build a web-based 3D rendering that matches the deck's constellation theme.
- He refuses tool scouting at this stage ("I want a plan, not you finding me things"), and requires the **simulation that produces the coordinates to be decoupled from the rendering**.
- Outcome: branch `workline/graph-to-vec`, the intent committed as `8ee11d3`, since folded into the [workline plan](../plan_graph-to-vec.md), no implementation.

## Verbatim

> Cleaned transcript of a voice conversation in French between Michaël (**Michaël**) and ChatGPT (**Assistant**), 2026-11-30, translated into English. Exported raw from the ChatGPT share page with `skills/shared-chat-discussion/scrape_shared_chat.py` on 2026-12-02 (135 messages).
>
> Cleaning conventions:
> - Michaël's fragmented utterances are joined into continuous turns, and the assistant's acknowledgements ("Mm-hmm", "OK", "I'm checking") are dropped.
> - In voice mode the assistant often produced two versions of the same answer, a spoken one and a written one. Only the more complete version is kept.
> - Removed at Michaël's request: an unclear remark about recent literature (with the assistant's truncated reply), the details of where the ideas notes are kept, and the details of a specific document-store scenario.
> - French is kept in parentheses only where the wording matters.
> - The `§` section headers are added by the cleaner.
> - The assistant's literature and product claims are reproduced as said. They have not been verified.

### § 1. Back to the ideas notes

**Michaël:** OK, pick up my ideas box.

**Assistant:** I've found your ideas box. We can pick up your existing ideas, add a new one or enrich a folder. I haven't changed anything yet.

**Michaël:** OK. Let's pick up the Graph-to-Vec part (*"graph to vek"*).

**Michaël:** How do you convert data from a graph database into a geometric space?

**Assistant:** I've reopened the *Extended Embeddings* folder of your ideas box. We had already structured the thinking around SECNA++ and Graph-to-Vec.

The central idea was to turn an organisational graph into a multidimensional vector space, independently of the documents' semantic content.

We had favoured a physical-simulation approach:

- Each node has a position in an N-dimensional space.
- Relations are represented by weighted attraction forces.
- Repulsion forces keep the system from collapsing.
- After convergence, the coordinates are the organisational embedding.

We had identified Force2Vec as a directly relevant scientific reference.

Then we had widened the vision: rather than always merging the semantic, organisational and temporal embeddings, build several complementary maps of the same corpus, usable by agents.

The main open point was the definition of a good organisational distance, and the stability of the coordinates as the graph evolves. No benchmark had validated the approach yet.

I've found the twelve research documents. We can pick up the thinking exactly where we left it, without changing anything for now.

### § 2. Weighting in existing methods

**Michaël:** So, what interests me is whether these existing methods have weighting systems. Because, in fact, not all documentary references carry the same weight.

**Assistant:** Yes, and I checked: several existing algorithms handle relation weights natively.

For example, **NetworkX Spring Layout** lets you give each link of the graph a weight. The larger the weight, the stronger the attraction. You can also freely choose the dimension of the geometric space, for example 32 or 64 dimensions.

ForceAtlas2 also lets you weight the relations and set the nodes' mass.

In your documentary context, I would distinguish two kinds of weighting:

- **The weight of the relation**: a mandatory normative reference could weigh 10, a technical dependency 5, a simple citation 1.
- **The intrinsic importance of the document**: an official reference, a validated specification or a working note do not have the same authority.

What's interesting for SECNA is that you could inject business knowledge directly into the construction of the geometry, without going through an LLM.

Careful, though: a node's physical mass is not necessarily the same thing as documentary authority. You would need to define how that authority influences the forces, then test the resulting geometry.

So the simulation engines already exist. Our real work would be to define the business rules that govern this geometry.

### § 3. What the papers tested

**Michaël:** Give me feedback on what was experimented in these papers, and what their conclusions are.

**Assistant:** What comes out of the literature is that your intuition is fairly well supported experimentally. I've taken three particularly interesting publications.

**1. ForceAtlas2 (2014): the influence of weights.** The researchers tried three levels of influence for the relation weights: none, proportional and amplified. They found that weighting changes the geometry of the graph considerably. They also tried a mechanism that distinguishes authoritative nodes from merely well-connected ones. That's particularly interesting for normative documents. Their goal, however, remains mainly visualisation. *(Source shown: PLOS One.)*

**2. Force2Vec (2020): validating the embeddings.** The researchers used force simulations to produce embeddings, then evaluated them on three tasks:

- predicting relations between nodes;
- classifying nodes;
- detecting clusters.

They report results comparable to or better than the classical methods tested, notably those based on random walks. That validates the analytical interest of the physical approach, beyond mere visualisation. *(Source shown: arxiv.org.)*

**3. SETSe (2020): probably the most interesting for your idea.** The researchers put the node attributes in directly as forces, and the relation weights as the stiffness coefficients of the springs. They tried their method on 500 synthetic graphs and on the Facebook networks of 100 universities. They managed to bring out some hidden structures. The results are encouraging, but not systematically better than other methods, and convergence time remains a limit. *(Source shown: Springer Nature Link.)*

**What I take from it for SECNA:** we could build a geometry that incorporates not only the documentary topology, but also the documents' authority, their validation status, the nature of their dependencies and their criticality.

What these publications do not yet show is that this geometry actually improves document search in a company. That's precisely where our experiment could bring something new.

### § 4. Why it isn't demonstrated

**Michaël:** Why isn't it demonstrated? Is it because they're not that interested, or because the results are bad?

**Assistant:** It's more a difference of scientific goal than a problem of bad results, from the publications I've just checked.

Force2Vec and SETSe try to show that a geometric representation preserves interesting properties of the graph. So they evaluate classification, link prediction or community detection, but not document relevance for a user directly.

On the other hand, I found very interesting work in the patent domain. Researchers already combine text embeddings with embeddings from citation graphs and inventor relations. Publications from 2026 even report improvements in document search from approaches combining graphs and semantics.

So there are positive results in neighbouring fields.

The specific difficulty of your approach is that organisational proximity and document relevance are not necessarily correlated. Two documents can be very close in the graph while dealing with completely different subjects.

But that's exactly where your SECNA++ vision makes sense: keep several independent geometries, and let the agent use them according to the nature of its search.

I haven't found a publication demonstrating precisely this architecture, with embeddings from physical simulations on an industrial document corpus. But I haven't found negative results that would rule it out either.

### § 5. Weights in the nodes, and the dynamics

**Michaël:** Yes, I want us to go back over this a bit. In particular, every time you talk to me about weighting, you talk about weighting on the links between the nodes. I'd rather be on weighting in the nodes themselves, because we have two kinds of force. We have attraction forces and repulsion forces. The repulsion force is the force between the objects. And the attraction forces are the tension forces (*"forces de tenseur"* — tension, per Michaël), and that's what brings the objects together. They all move away from one another, they naturally drift, and there are return forces, which are the tension forces. It's close to molecular physics.

**Assistant:** Yes, I see the distinction you're making better now. You want to give the nodes themselves intrinsic physical properties, independently of the relations they have.

We could indeed take inspiration from molecular physics, with three distinct parameters:

- The **charge of the node**, which sets how strongly it repels the other nodes.
- The **stiffness of the links**, which sets the return force between two connected nodes.
- The **mass of the node**, which sets its inertia, and so its mobility during the simulation.

The whole system evolves until it reaches an energy equilibrium.

But there's an important distinction: in a classical simulation, mass influences the dynamics of convergence, not necessarily the final geometry. Charge, on the other hand, changes that geometry directly.

What would be interesting for Graph-to-Vec is to experiment with different intrinsic properties of the documents — their authority, their criticality, their normative status — and to find out how these properties can shape the geometric space independently of the graph's topology.

We're indeed closer to a molecular-dynamics simulation than to a plain graph-visualisation algorithm.

**Michaël:** Yes. The principle is the dynamics, that's what's nice.

### § 6. Activity history as weight

**Michaël:** My point is that we have properties. You have authority properties, and so on — depending on the document's type, maybe, and even that I'm not sure. But above all there's something very simple we can retrieve: the number of times a document has been read, consulted. Its history, in fact. A document that is consulted a lot is an authority document. Then a document that is modified a lot is potentially a document with less authority, if it has a stability problem. We could work on that: the number of times the documents have been accessed and so on is part of their weight. It's part of their importance in the documentary resource. A document that is never used is almost dead.

**Assistant:** And this is where it gets interesting: we no longer try to define a document's importance arbitrarily. We try to make it emerge from its usage history.

For each document, we could retrieve several intrinsic properties:

- the number of views;
- the number of distinct readers;
- the frequency and recency of views;
- the frequency of edits;
- the time elapsed since the last edit.

A document viewed regularly for five years by hundreds of people, but very rarely edited, is potentially a documentary pillar of the organisation.

Conversely, a document that is much viewed and constantly edited could be a zone of intense, but still unstable, activity.

So I wouldn't immediately merge these properties into a single authority score. I would keep them as independent physical properties of the node.

And above all, the geometry could evolve over time. We could watch centres of activity appear, move, settle or disappear.

In the end, we would no longer simply be mapping the company's documentary heritage, but also the dynamics of how its knowledge circulates.

### § 7. Readers in the graph

**Michaël:** Do we bring the readers into the graph? First, do we have this information, perhaps — who consulted what?

**Assistant:** Yes, I would bring them into the graph. Because the number of views tells us about a document's importance, but the readers' identity tells us about its place in the organisation.

We would then have a heterogeneous graph with three kinds of relations:

- Document–document: documentary references and dependencies.
- Reader–document: views and edits.
- Reader–reader: organisational relations, teams, collaborations.

Two documents that never reference each other, but are regularly viewed by the same people, could naturally move closer in the geometric space.

We would make documentary communities emerge from real usage, independently of the administrative classification.

We would, however, need to normalise reader activity, so that an extremely active user or an automated agent does not distort the whole geometry. And ideally pseudonymise the readers, so as not to turn this documentary map into a tool for individual surveillance.

What I like about this approach is that the real organisation of knowledge could emerge from the simulation, without our having to define it beforehand.

**Michaël:** Yes, I'm not against that.

### § 8. Literature on usage-based maps

**Michaël:** Do we find things like this in the literature?

**Assistant:** Yes, and I found a Google Research publication that is particularly close to what you describe.

**1. *Learning to Cluster Documents into Workspaces Using Large Scale Activity Logs* — Google, KDD 2020.** The researchers use Google Drive activity histories to group documents by their real usage rather than by their text. They show that co-viewing signals are very effective for building document groups. They even validated the approach in production: users accepted the proposed groupings more often. *(Source shown: Google Research.)*

**2. *Clickstream Data Yields High-Resolution Maps of Science* — 2009.** Even closer to your map vision. The researchers built a map of scientific knowledge from the viewing histories of publications. This map reveals disciplinary proximities that classical citation graphs capture less well, and it reflects contemporary scientific activity more closely. *(Source shown: PubMed Central.)*

**3. LightGCN — 2020.** This approach builds embeddings by putting users and the items they view directly into the same bipartite graph. The results show an average relative improvement of 16 % over the NGCF recommendation model tested. *(Source shown: arXiv.)*

So the scientific interest of using such data has already been shown.

What I haven't found yet is the exact combination you have in mind: a multidimensional physical simulation in which readers and documents coexist, with intrinsic properties that evolve with their activity history.

That's the combination I would try to experiment with in Graph-to-Vec.

### § 9. A simple case: back to SECNA

**Michaël:** Yes, we could put ourselves in a simple case.

**Assistant:** We could start from an extremely simple case: a company with 100 documents and 10 employees spread across three teams.

We generate three kinds of documents: documents specific to each team, cross-team documents and abandoned documents.

Then we simulate six months of views and edits, and we build our physical system:

- Documents and readers are particles.
- All particles repel each other.
- Each view creates or strengthens an attraction force between a reader and a document.
- References between documents are also return forces.
- The particles' intrinsic properties evolve with their history.

We run the simulation without telling it that the three teams exist.

The first goal would be to check whether the organisational structure emerges spontaneously from the dynamics. Then to check whether the cross-team documents sit in an intermediate position between the communities.

That would be a first proof of concept, fully synthetic, without an LLM and without needing access to a real document store.

**Michaël:** No. No, no, no. Stop, stop. We could start with something simple already. We take SECNA. Go look at SECNA. It's our repository: `mdussere/secna` (*"M Dusser, SECNA"*).

**Assistant:** I've reopened the SECNA repository and reread the README. We already have a working demonstrator on 14,947 pull requests, from 137 repositories of the LangChain organisation.

So we already have a real corpus, an embedding chain, a clustering into 100 groups and an aggregated map in seven themes. The full notebook also contains an analysis of the pull requests' authors.

So we could start directly from this corpus and this existing infrastructure, without inventing synthetic data.

I haven't changed anything. I'm listening.

### § 10. A graph from the pull requests

**Michaël:** Exactly. We did three months, we can pull a year. We pull a year of it, we make links, we make a graph database from the pull requests. Using — we have the contributors, we have the projects, we have the files. Well, maybe we won't go down to the files, but we have at least the repositories. Just the contributors, the repositories, maybe the branches. In a PR, do we have the branch it comes from or not?

**Assistant:** Yes. In the GitHub API, each pull request contains two objects:

- **Head**: the source branch, its repository and the commit SHA.
- **Base**: the target branch, its repository and the commit SHA.

So we also know whether the contribution comes from an external fork.

For our SECNA graph, we natively have the contributors, the pull requests, the repositories and the source and target branches. We can also retrieve the reviewers, the comments and the changed files through additional API calls.

We already have enough material to build a fairly rich graph, without analysing a single line of text.

**Michaël:** We have the files too.

**Assistant:** And the files. We can get the changed files, but it's an extra API call. Either way, we already have enough to build a rich graph without analysing a single line of text.

### § 11. A branch, an intent, a plan

**Michaël:** Yes. We're going to start again from SECNA. Do you have access to SECNA or not?

**Assistant:** Yes, I have access, read and write. Tell me where you want to start.

**Michaël:** OK. I'll start by making a branch: branch `workline/plan`. The workline, we'll call it Graph-to… (*"graph to"*).

**Assistant:** The branch `workline/plan` is created in the repository `mdussere/secna`, from `main`. We can prepare the Graph-to-Vec experiment plan there without touching the main branch. No file has been changed.

**Michaël:** OK. The plan is simple: run the experiment. So first, write an intent and choose our graph database — like the rest, we need something very simple, in-memory, and so on. For the implementation, we'll build on the existing implementation; then we choose. We need an intent on what we put in our graph, and then our numerical-simulation tests. We also need something for the rendering, because it's visual, in fact — it's very visual. I'd say a 3D rendering: if we had something that allowed a web-based 3D rendering, that would be perfect. All the more since it would go very well with the constellation theme we have in the presentation.

**Assistant:** There is an open-source library called **3D Force Graph**, based on Three.js and WebGL. It runs directly in the browser, with a physics-simulation engine and a camera for navigating the graph. *(Source shown: GitHub.)*

We could take up SECNA's aesthetic exactly: black background, luminous particles, constellations, with the possibility of watching the simulation converge live.

I would nevertheless separate the numerical simulation engine from the rendering engine, to keep all our experimental freedom.

I've created the branch `workline/graph-to-vec` and saved a first `INTENT.md` with this direction. NetworkX and 3D Force Graph are the technical candidates retained provisionally. Nothing is implemented or tested yet.

### § 12. A plan, and simulation decoupled from rendering

**Michaël:** No. No, no. First, I don't want you to find me things, I want you to make a plan. It's just a plan you're making. And then, in fact, I want to decouple the simulation that produces my coordinates from the rendering. So prepare the plan, commit all that, and we stop there.

**Assistant:** The plan is finalised and committed in `mdussere/secna`, on the branch `workline/graph-to-vec`.

It has five steps:

1. Reuse of the SECNA corpus over one year, and choice of a simple, in-memory graph database.
2. An intent defining the entities, the relations and the nodes' intrinsic properties.
3. An intent for, and experiments with, the numerical simulation that produces the coordinates.
4. An independent web 3D rendering, in the spirit of SECNA's constellations.
5. A comparison of the organisational and semantic geometries.

Simulation and rendering are explicitly decoupled. No technology choice is imposed.

Commit: `8ee11d3`.

No implementation started, no change to `main`. We stop at the plan.

**Assistant:** We stop there. Bye.
