"""Pure, deterministic rendering of a RepoGraph into the graphify.html artifact.

This module owns no I/O and no network. It turns a `RepoGraph` (from
`code_intelligence.graph.builder`) into a self-contained interactive HTML page
plus a JSON-safe data block. Escaping is context-specific:

- human-readable HTML text/attributes -> `html.escape`
- the `<script type="application/json">` data block -> `safe_json_script`
  (JSON serialization with `<`, `>`, `&`, U+2028/U+2029 escaped as \\uXXXX so
  `</script>` can never terminate the block; parsed with JSON.parse, no eval).
"""

from __future__ import annotations

import html
import json
from typing import Any

from code_intelligence.graph.models import GraphEdge, GraphNode, RepoGraph
from shared.api_contracts.models import CodeLocation

SCHEMA_VERSION = "buglens.repo-graph.v1"

# Deterministic node ordering applied BEFORE any truncation decision.
def _node_sort_key(node: GraphNode) -> tuple[str, str, int, str]:
    return (
        node.kind,
        node.file_path,
        node.start_line if node.start_line is not None else 0,
        node.symbol or "",
    )


def safe_json_script(obj: Any) -> str:
    """Serialize ``obj`` to a JSON string safe to embed in a <script> element."""
    raw = json.dumps(obj, separators=(",", ":"), ensure_ascii=True)
    # Escape characters that can terminate or confuse a script element.
    raw = raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return raw


def graph_stats(graph: RepoGraph) -> dict[str, int]:
    """Post-cleanup counts: files, symbols, edges, invalid_files."""
    files = sum(1 for n in graph.nodes if n.kind == "file")
    symbols = sum(1 for n in graph.nodes if n.kind != "file")
    return {
        "files": files,
        "symbols": symbols,
        "edges": len(graph.edges),
        "invalid_files": graph.skipped_files,
    }


def truncate_graph(graph: RepoGraph, max_nodes: int = 2000) -> RepoGraph:
    """Deterministically truncate ``graph`` to at most ``max_nodes`` nodes.

    Symbol nodes are dropped first; if file nodes alone exceed the cap, file
    nodes are dropped too. After any drop, every edge referencing a dropped
    node is removed (no dangling edges). Counts are recorded on the returned
    graph. Node/edge ordering is made deterministic before any decision so
    repeated builds retain identical survivors.
    """
    if max_nodes < 0:
        max_nodes = 0

    # Build a node-id remapping from old index -> position in sorted order.
    order = sorted(range(len(graph.nodes)), key=lambda i: _node_sort_key(graph.nodes[i]))
    sorted_nodes = [graph.nodes[i] for i in order]
    old_to_sorted = {old: new for new, old in enumerate(order)}

    # Remap edges to sorted indices, drop edges pointing out of range (none yet,
    # but defensive), and sort them deterministically.
    remapped_edges: list[GraphEdge] = []
    for e in graph.edges:
        if e.src >= len(graph.nodes) or e.dst >= len(graph.nodes):
            continue
        remapped_edges.append(
            GraphEdge(kind=e.kind, src=old_to_sorted[e.src], dst=old_to_sorted[e.dst])
        )
    remapped_edges.sort(key=lambda e: (e.kind, e.src, e.dst))

    if len(sorted_nodes) <= max_nodes:
        out = RepoGraph(
            nodes=list(sorted_nodes),
            edges=remapped_edges,
            skipped_files=graph.skipped_files,
            truncated=False,
            dropped_symbols=0,
            dropped_files=0,
        )
        return out

    files_idx = [i for i, n in enumerate(sorted_nodes) if n.kind == "file"]
    symbols_idx = [i for i, n in enumerate(sorted_nodes) if n.kind != "file"]

    # Prefer keeping files: keep up to max_nodes files; if that's not enough
    # space, keep max_nodes files and zero symbols.
    if len(files_idx) >= max_nodes:
        kept_file_set = set(files_idx[:max_nodes])
        kept_symbol_set: set[int] = set()
    else:
        kept_file_set = set(files_idx)
        remaining = max_nodes - len(kept_file_set)
        kept_symbol_set = set(symbols_idx[:remaining])

    kept = kept_file_set | kept_symbol_set
    dropped_symbols = len(symbols_idx) - len(kept_symbol_set)
    dropped_files = len(files_idx) - len(kept_file_set)

    new_nodes: list[GraphNode] = []
    old_sorted_to_new: dict[int, int] = {}
    for i, n in enumerate(sorted_nodes):
        if i in kept:
            old_sorted_to_new[i] = len(new_nodes)
            new_nodes.append(n)

    # Remove edges whose source or target was dropped; remap the rest.
    new_edges: list[GraphEdge] = []
    for e in remapped_edges:
        if e.src in old_sorted_to_new and e.dst in old_sorted_to_new:
            new_edges.append(
                GraphEdge(kind=e.kind, src=old_sorted_to_new[e.src], dst=old_sorted_to_new[e.dst])
            )
    new_edges.sort(key=lambda e: (e.kind, e.src, e.dst))

    return RepoGraph(
        nodes=new_nodes,
        edges=new_edges,
        skipped_files=graph.skipped_files,
        truncated=True,
        dropped_symbols=dropped_symbols,
        dropped_files=dropped_files,
    )


def _positions(graph: RepoGraph) -> tuple[dict[int, tuple[int, int]], int, int]:
    """Deterministic layout: files as columns, symbols stacked under their file."""
    files = [i for i, n in enumerate(graph.nodes) if n.kind == "file"]
    symbols_by_file: dict[int, list[int]] = {f: [] for f in files}
    # symbols follow their defining file: file node is the src of a defines edge.
    for e in graph.edges:
        if e.kind == "defines" and e.src in symbols_by_file:
            symbols_by_file[e.src].append(e.dst)
    for f in symbols_by_file:
        symbols_by_file[f].sort(
            key=lambda i: (graph.nodes[i].start_line or 0, graph.nodes[i].symbol or "")
        )

    col_w = 220
    row_h = 26
    x0 = 40
    y0 = 60
    pos: dict[int, tuple[int, int]] = {}
    max_y = y0
    for ci, f in enumerate(files):
        x = x0 + ci * col_w
        y = y0
        pos[f] = (x, y)
        y += 40
        for s in symbols_by_file[f]:
            pos[s] = (x + 14, y)
            y += row_h
        max_y = max(max_y, y + 20)
    width = max(200, x0 + len(files) * col_w + 40)
    height = max(200, max_y + 40)
    return pos, width, height


def _ast_tree_html(graph: RepoGraph) -> str:
    """Indented file -> class/function tree from the same graph data."""
    lines: list[str] = ['<div class="ast-tree">']
    defines: dict[int, list[int]] = {}
    for e in graph.edges:
        if e.kind == "defines":
            defines.setdefault(e.src, []).append(e.dst)
    files = [i for i, n in enumerate(graph.nodes) if n.kind == "file"]
    for f in files:
        fn = graph.nodes[f]
        lines.append(f'<div class="tree-file">{html.escape(fn.file_path)}</div>')
        children = sorted(
            defines.get(f, []),
            key=lambda i: (graph.nodes[i].start_line or 0, graph.nodes[i].symbol or ""),
        )
        for c in children:
            cn = graph.nodes[c]
            lines.append(
                f'<div class="tree-symbol tree-{cn.kind}">'
                f'&nbsp;&nbsp;{html.escape(cn.kind)} {html.escape(cn.symbol or "")}</div>'
            )
    lines.append("</div>")
    return "\n".join(lines)


def render_graphify_html(graph: RepoGraph, flagged: list[CodeLocation], title: str) -> str:
    """Render a self-contained interactive HTML artifact from ``graph``."""
    stats = graph_stats(graph)
    # Flagged node matching: file_path equality + symbol/start_line containment.
    flagged_indices: list[int] = []
    unmatched: list[str] = []
    for loc in flagged:
        matched = False
        for i, n in enumerate(graph.nodes):
            if n.file_path != loc.file_path:
                continue
            if loc.symbol is not None and n.symbol != loc.symbol:
                continue
            if loc.start_line is not None and n.start_line is not None:
                end = n.end_line or n.start_line
                if not (n.start_line <= loc.start_line <= end):
                    continue
            flagged_indices.append(i)
            matched = True
        if not matched:
            label = f"{loc.file_path}" + (f" / {loc.symbol}" if loc.symbol else "")
            unmatched.append(label)

    pos, width, height = _positions(graph)

    # Node/edge data for the JS layer (positions included).
    node_data = [
        {
            "id": i,
            "kind": n.kind,
            "file_path": n.file_path,
            "symbol": n.symbol,
            "start_line": n.start_line,
            "end_line": n.end_line,
            "x": pos.get(i, (0, 0))[0],
            "y": pos.get(i, (0, 0))[1],
        }
        for i, n in enumerate(graph.nodes)
    ]
    edge_data = [
        {"id": k, "kind": e.kind, "src": e.src, "dst": e.dst}
        for k, e in enumerate(graph.edges)
    ]

    data_block = safe_json_script(
        {
            "schema": SCHEMA_VERSION,
            "nodes": node_data,
            "edges": edge_data,
            "stats": stats,
            "truncated": graph.truncated,
            "dropped_symbols": graph.dropped_symbols,
            "dropped_files": graph.dropped_files,
            "flagged": flagged_indices,
        }
    )

    safe_title = html.escape(title or "Code graph")
    svg_edges = "\n".join(
        f'<line class="edge edge-{e.kind}" x1="{pos[e.src][0] + 60}" y1="{pos[e.src][1] + 8}" '
        f'x2="{pos[e.dst][0]}" y2="{pos[e.dst][1] + 8}" />'
        for e in graph.edges
        if e.src in pos and e.dst in pos
    )
    svg_nodes = "\n".join(
        f'<g class="node node-{n.kind}{" flagged" if i in flagged_indices else ""}" '
        f'transform="translate({pos[i][0]},{pos[i][1]})" data-id="{i}">'
        f'<rect width="200" height="26" rx="4" />'
        f'<text x="8" y="17">{html.escape(n.symbol or n.file_path.split("/")[-1])}</text>'
        f"</g>"
        for i, n in enumerate(graph.nodes)
        if i in pos
    )

    unmatched_html = "".join(
        f'<li class="unmatched">{html.escape(u)} — not in graph</li>' for u in unmatched
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Code graph</title>
<style>
  body {{ font: 14px/1.4 system-ui, sans-serif; margin: 0; background: #0f172a; color: #e2e8f0; }}
  header {{ padding: 12px 16px; border-bottom: 1px solid #334155;
            display: flex; gap: 16px; align-items: center; }}
  header h1 {{ font-size: 16px; margin: 0; }}
  .tabs {{ display: flex; gap: 8px; }}
  .tabs button {{ background: #1e293b; color: #e2e8f0; border: 1px solid #475569;
                  padding: 4px 10px; cursor: pointer; border-radius: 4px; }}
  .tabs button.active {{ background: #334155; }}
  .stats {{ font-family: ui-monospace, monospace; font-size: 12px; color: #94a3b8; }}
  .view {{ display: none; padding: 8px; }}
  .view.active {{ display: block; }}
  svg {{ width: 100%; height: 70vh; background: #020617; border: 1px solid #1e293b; }}
  .edge {{ stroke: #475569; stroke-width: 1.2; fill: none; }}
  .edge.imports {{ stroke: #38bdf8; }}
  .node rect {{ fill: #1e293b; stroke: #475569; }}
  .node.file rect {{ fill: #1e3a8a; stroke: #60a5fa; }}
  .node.flagged rect {{ stroke: #f87171; stroke-width: 2.5; }}
  .node text {{ fill: #e2e8f0; font-size: 11px; pointer-events: none; }}
  .ast-tree div {{ padding: 2px 0; font-family: ui-monospace, monospace; font-size: 12px; }}
  .tree-file {{ color: #93c5fd; font-weight: 600; }}
  .tree-class {{ color: #fbbf24; }}
  .tree-function {{ color: #86efac; }}
  .legend {{ padding: 8px 16px; font-size: 12px; color: #94a3b8; }}
  .legend ul {{ margin: 4px 0; padding-left: 18px; }}
  .truncated {{ color: #fca5a5; font-weight: 600; }}
</style>
</head>
<body>
<header>
  <h1>{safe_title}</h1>
  <div class="tabs">
    <button id="tab-code" class="active" onclick="showTab('code')">Code Graph</button>
    <button id="tab-tree" onclick="showTab('tree')">AST Tree</button>
  </div>
  <span class="stats">{stats['files']} FILES · {stats['symbols']} SYMBOLS ·
    {stats['edges']} EDGES{(" · TRUNCATED" if graph.truncated else "")}</span>
</header>
<div id="view-code" class="view active">
  <svg viewBox="0 0 {width} {height}" id="graph-svg">
    <g id="viewport">
      {svg_edges}
      {svg_nodes}
    </g>
  </svg>
</div>
<div id="view-tree" class="view">
  {_ast_tree_html(graph)}
</div>
<div class="legend">
  <span>edges: defines (grey), imports (blue). Flagged locations are outlined in red.</span>
  {('<span class="truncated">Truncated: dropped '
    + str(graph.dropped_symbols) + ' symbols, ' + str(graph.dropped_files)
    + ' files.</span>') if graph.truncated else ''}
  {('<ul>' + unmatched_html + '</ul>') if unmatched else ''}
</div>
<script type="application/json" id="buglens-graph-data">{data_block}</script>
<script>
  function showTab(name) {{
    document.getElementById('view-code').classList.toggle('active', name === 'code');
    document.getElementById('view-tree').classList.toggle('active', name === 'tree');
    document.getElementById('tab-code').classList.toggle('active', name === 'code');
    document.getElementById('tab-tree').classList.toggle('active', name === 'tree');
    if (name === 'tree') location.hash = '#tree';
    else history.replaceState(null, '', location.pathname + location.search);
  }}
  window.addEventListener('hashchange', function() {{
    showTab(location.hash === '#tree' ? 'tree' : 'code');
  }});
  if (location.hash === '#tree') showTab('tree');
  // pan/zoom
  (function() {{
    var svg = document.getElementById('graph-svg');
    var vp = document.getElementById('viewport');
    var scale = 1, tx = 0, ty = 0;
    var dragging = false, lx = 0, ly = 0;
    svg.addEventListener('mousedown', function(e) {{
      dragging = true; lx = e.clientX; ly = e.clientY;
    }});
    window.addEventListener('mouseup', function() {{ dragging = false; }});
    window.addEventListener('mousemove', function(e) {{
      if (!dragging) return;
      tx += e.clientX - lx; ty += e.clientY - ly; lx = e.clientX; ly = e.clientY;
      vp.setAttribute('transform', 'translate(' + tx + ',' + ty + ') scale(' + scale + ')');
    }});
    svg.addEventListener('wheel', function(e) {{
      e.preventDefault();
      scale = Math.max(0.2, Math.min(4, scale * (e.deltaY < 0 ? 1.1 : 0.9)));
      vp.setAttribute('transform', 'translate(' + tx + ',' + ty + ') scale(' + scale + ')');
    }});
  }})();
  // data is available for future agent consumption:
  window.__BUGLENS_GRAPH__ = JSON.parse(document.getElementById('buglens-graph-data').textContent);
</script>
</body>
</html>"""
