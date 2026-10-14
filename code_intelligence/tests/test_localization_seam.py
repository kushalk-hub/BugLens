"""Seam tests: public code_intelligence.localization.localize (env-only path)."""


def test_seam_returns_blueprints_for_bl001(monkeypatch):
    monkeypatch.setenv("SAMPLE_REPO_PATH", "sample_repo/src/tinyroute")
    from code_intelligence.localization import localize
    from shared.api_contracts.models import InvestigationCreateRequest

    bug = InvestigationCreateRequest(
        title="Child blueprint does not inherit parent prefix",
        description="register_blueprint loses /shop prefix, /items instead of /shop/items",
    )
    locs = localize(bug, [])
    assert locs and locs[0].file_path.endswith("blueprints.py")
    assert locs[0].symbol == "register_blueprint"


def test_seam_empty_without_repo_path(monkeypatch):
    monkeypatch.delenv("SAMPLE_REPO_PATH", raising=False)
    from code_intelligence.localization import localize
    from shared.api_contracts.models import InvestigationCreateRequest

    bug = InvestigationCreateRequest(
        title="Child blueprint prefix lost",
        description="register_blueprint",
    )
    assert localize(bug, []) == []
