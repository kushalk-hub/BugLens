# ai/workflows

The LangGraph investigation workflow.

Suggested files:
- `state.py` — the workflow state (bug, history matches, code locations, plan, test run, verdict).
- `nodes.py` — one function per step: `retrieve`, `localize`, `plan`, `run_tests`, `verify`.
- `investigation_graph.py` — wires nodes into a graph; `run_investigation(...)` entry point.

Rules:
- Nodes call only public module functions.
- The graph proposes; it never decides the verdict or executes arbitrary commands.
- Keep the graph small; a plain function sequence is an acceptable fallback for the MVP.

Owner: Member 2.
