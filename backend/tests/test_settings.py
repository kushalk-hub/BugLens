"""Both settings objects must read the same environment variables.

``ai/config.py`` states that it reads the same variables as the backend "so both
paths agree". That was not true for the LLM timeout: the variable documented in
``.env.example`` is ``LLM_REQUEST_TIMEOUT_SECONDS`` while the field is
``llm_timeout_seconds``, so changing the documented variable had no effect on
anything — a silently ignored setting. ``LLM_MAX_RETRIES`` was ignored the same
way (it is not read anywhere in the code).

``_env_file=None`` is passed so the tests are hermetic: they assert what the
*environment* does, not what this machine's untracked ``.env`` happens to say.
"""

from __future__ import annotations

import pytest

from ai.config import Settings as AiSettings
from backend.app.core.config import Settings as BackendSettings

SETTINGS_CLASSES = [BackendSettings, AiSettings]


@pytest.mark.parametrize("settings_class", SETTINGS_CLASSES)
def test_documented_timeout_variable_is_honoured(monkeypatch, settings_class):
    monkeypatch.setenv("LLM_REQUEST_TIMEOUT_SECONDS", "123")
    monkeypatch.delenv("LLM_TIMEOUT_SECONDS", raising=False)

    assert settings_class(_env_file=None).llm_timeout_seconds == 123.0


@pytest.mark.parametrize("settings_class", SETTINGS_CLASSES)
def test_legacy_field_name_still_works(monkeypatch, settings_class):
    monkeypatch.delenv("LLM_REQUEST_TIMEOUT_SECONDS", raising=False)
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "45")

    assert settings_class(_env_file=None).llm_timeout_seconds == 45.0


@pytest.mark.parametrize("settings_class", SETTINGS_CLASSES)
def test_both_paths_agree_on_the_default_timeout(monkeypatch, settings_class):
    for name in ("LLM_REQUEST_TIMEOUT_SECONDS", "LLM_TIMEOUT_SECONDS"):
        monkeypatch.delenv(name, raising=False)

    defaults = {cls: cls(_env_file=None).llm_timeout_seconds for cls in SETTINGS_CLASSES}

    assert defaults[BackendSettings] == defaults[AiSettings]
    assert defaults[SETTINGS_CLASSES[0]] > 0


@pytest.mark.parametrize("settings_class", SETTINGS_CLASSES)
def test_max_retries_variable_is_read(monkeypatch, settings_class):
    monkeypatch.setenv("LLM_MAX_RETRIES", "3")

    assert settings_class(_env_file=None).llm_max_retries == 3
