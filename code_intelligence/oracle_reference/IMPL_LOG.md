# Implementation Log — oracle_reference/

## Folder purpose (moved into code_intelligence/)
Reference fix and verification for the `tinyroute` blueprint routing bug reproduced against `sample_repo/`.

## Key files
- `blueprints_fixed.py` — fixed `Blueprint` class with `register_blueprint()` that correctly propagates parent `url_prefix` to child routes (fixes `/items` → `/shop/items`)
- `verify_fix.py` — script that runs buggy baseline check (`check_buggy()`) and prints expected failure; references fixed module at `D:\BugLens\code_intelligence\oracle_reference`

## Changes made
- Moved from repo root (`oracle_reference/`) to `code_intelligence/oracle_reference/` to align with module boundaries.
- No edits to file contents; pure relocation.
