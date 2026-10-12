# code_intelligence/parsing

Language parsers that turn source files into structured symbols.

Suggested files:
- `ast_indexer.py` — Python `ast`-based indexer: functions, classes, line ranges, docstrings.
- `tree_sitter.py` — (later) multi-language parser adapter behind the same interface.

Rules:
- Parsing gives **structure**, not root causes.
- Never raise on a single malformed file; skip and continue.
- Return a uniform symbol shape regardless of parser.

Owner: Member 4.
