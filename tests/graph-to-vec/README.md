# tests/graph-to-vec

The tests of the workline `graph-to-vec` ([plan](../../worklines/graph-to-vec/plan_graph-to-vec.md)): all its code, as progressive pytest.

- One file per advance, named after the plan step: `test_<step><substep>_<name>.py` (for example `test_0102_first_graph.py`). A settled file is not reworked; the next stage starts in a new file.
- Tests that need the network or a browser are marked `live` or `integration`.
- Outputs go to `data/` here, which Git ignores.

Run: `uv run pytest tests/graph-to-vec` (or a bare `uv run pytest`).
