def test_localize_bl001_returns_blueprints_top1():
    from code_intelligence.symbols.localize import localize
    from shared.api_contracts.models import InvestigationCreateRequest

    bug = InvestigationCreateRequest(
        title="Child blueprint does not inherit parent prefix",
        description="register_blueprint loses /shop prefix, "
        "route stays /items instead of /shop/items",
    )
    locs = localize(bug, repo_path="sample_repo/src/tinyroute")
    assert locs, "expected at least one candidate"
    assert locs[0].file_path.endswith("blueprints.py")
    assert locs[0].symbol == "register_blueprint"


def test_localize_vague_bug_returns_empty():
    from code_intelligence.symbols.localize import localize
    from shared.api_contracts.models import InvestigationCreateRequest

    bug = InvestigationCreateRequest(
        title="Something feels off sometimes",
        description="unspecified behavior with no keywords matching code",
    )
    assert localize(bug, repo_path="sample_repo/src/tinyroute") == []


def test_localize_uses_history_hints_without_treating_as_proof():
    from code_intelligence.symbols.localize import localize
    from shared.api_contracts.models import HistoryMatch, InvestigationCreateRequest

    bug = InvestigationCreateRequest(
        title="Blueprint prefix lost",
        description="child route missing parent prefix",
    )
    hist = [
        HistoryMatch(
            record_id="r1",
            title="prefix bug",
            snippet="prefix",
            affected_files=["src/tinyroute/blueprints.py"],
            score=0.9,
        )
    ]
    locs = localize(bug, history=hist, repo_path="sample_repo/src/tinyroute")
    assert any(loc.file_path.endswith("blueprints.py") for loc in locs)
    assert "hint" in locs[0].reason.lower() or "history" in locs[0].reason.lower()
