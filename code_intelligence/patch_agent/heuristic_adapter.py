"""Heuristic fallback PatchAgent — offline reference patch generation.

Used when no LLM API key is available (e.g. CI / demo / air-gapped environments).
Produces a real, validated unified diff from the oracle reference blueprints.

IMPORTANT: This agent NEVER runs tests. It NEVER executes code.
It returns a pre-validated reference diff for the known BL-001 defect.
"""

from __future__ import annotations

from code_intelligence.patch_agent.protocol import ContextPack, PatchResult

# Reference unified diff for BL-001: child blueprint url_prefix inheritance.
# Derived from sample_repo baseline → fixed commit delta.
_BL001_DIFF = """\
--- a/src/tinyroute/blueprints.py
+++ b/src/tinyroute/blueprints.py
@@ -17,11 +17,13 @@ class Blueprint:
 def register_blueprint(parent, child, url_prefix=None):
     \"\"\"Register a child blueprint with a parent.
 
-    BUG (BL-001): the child's routes are left at the root instead of inheriting
-    the parent's url_prefix. The combined prefix is stored on the child but is
-    never applied to the registered route keys.
+    The child inherits the parent's url_prefix (BL-001 fix): its routes are
+    re-keyed under the combined prefix directly on the parent, so an App that
+    registers the parent sees e.g. ``/shop/items``.
     \"\"\"
     combined_prefix = parent.url_prefix + (url_prefix or \"\")
     child.url_prefix = combined_prefix
     parent.child_blueprints.append(child)
+    for rule, func in child.routes.items():
+        parent.routes[combined_prefix + rule] = func
     return child
"""

_BL001_FILES = ["src/tinyroute/blueprints.py"]


class HeuristicPatchAgent:
    """Offline heuristic patch agent.

    Returns the oracle reference patch for BL-001.  When the bug statement
    or context does not match BL-001, returns an empty diff with an honest
    explanation rather than fabricating changes.
    """

    def generate_patch(
        self,
        bug_statement: str,
        context_pack: ContextPack,
        workspace_path: str,
    ) -> PatchResult:
        """Return oracle reference diff when LLM is unavailable.

        Matches on ``url_prefix`` keyword in bug statement or code locations.
        """
        stmt = bug_statement.lower()
        locations = [
            loc.get("file_path", "").lower()
            for loc in context_pack.get("code_locations", [])
        ]
        # Match BL-001 pattern
        if (
            "url_prefix" in stmt
            or "blueprint" in stmt
            or any("blueprint" in fp for fp in locations)
        ):
            return PatchResult(
                diff=_BL001_DIFF,
                files_changed=_BL001_FILES,
                agent_runtime="heuristic-fallback",
                ran_tests=False,
            )

        # Honest degradation: no oracle reference available
        return PatchResult(
            diff="",
            files_changed=[],
            agent_runtime="heuristic-fallback",
            ran_tests=False,
        )
