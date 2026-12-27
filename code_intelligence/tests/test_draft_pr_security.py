import pytest

from code_intelligence.pr.draft_pr import validate_target_repo


def test_draft_pr_target_must_be_allowlisted(monkeypatch):
    monkeypatch.delenv("BUGLENS_DRAFT_PR_ALLOWED_REPOS", raising=False)
    with pytest.raises(ValueError, match="allowlist must be configured"):
        validate_target_repo("https://github.com/kushalk-hub/buglens-sample-repo.git")

    monkeypatch.setenv("BUGLENS_DRAFT_PR_ALLOWED_REPOS", "kushalk-hub/buglens-sample-repo")
    assert validate_target_repo(
        "https://github.com/kushalk-hub/buglens-sample-repo.git"
    ) == "kushalk-hub/buglens-sample-repo"
    with pytest.raises(ValueError, match="not in the configured allowlist"):
        validate_target_repo("https://github.com/another-owner/private-repo")
