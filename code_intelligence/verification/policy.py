"""Verdict policy snapshot — frozen configuration for deterministic verification."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class VerdictPolicy(BaseModel):
    """Frozen policy snapshot for verdict determination.

    The version string identifies which policy produced a verdict,
    enabling audit and threshold retuning.
    """
    model_config = ConfigDict(frozen=True)

    version: str
    require_same_command: bool = True
    require_untampered_target: bool = True
