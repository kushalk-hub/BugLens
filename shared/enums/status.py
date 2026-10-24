"""Canonical status and type enums for BugLens.

These are the single source of truth. Do not re-declare these string values
anywhere else in the codebase (or the database CHECK constraints drift).
"""

from enum import StrEnum


class SourceType(StrEnum):
    MANUAL = "MANUAL"
    JIRA = "JIRA"
    GITHUB_ISSUE = "GITHUB_ISSUE"
    GITHUB_PR = "GITHUB_PR"
    CONFLUENCE = "CONFLUENCE"
    RCA = "RCA"
    SYNTHETIC = "SYNTHETIC"
    BUGZILLA = "BUGZILLA"


class Severity(StrEnum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class InvestigationStatus(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    BLOCKED = "BLOCKED"
    FAILED = "FAILED"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class StepStatus(StrEnum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    DONE = "DONE"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class TestOutcome(StrEnum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    NOT_RUN = "NOT_RUN"
    INCONCLUSIVE = "INCONCLUSIVE"


class VerificationStatus(StrEnum):
    VERIFIED = "VERIFIED"
    NOT_VERIFIED = "NOT_VERIFIED"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    BLOCKED = "BLOCKED"


class ReviewDecision(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"


class EvidenceType(StrEnum):
    HISTORY = "HISTORY"
    CODE = "CODE"
    TEST = "TEST"
    DOCUMENT = "DOCUMENT"


class HypothesisStatus(StrEnum):
    PROPOSED = "PROPOSED"
    SUPPORTED = "SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    UNKNOWN = "UNKNOWN"


class WebhookProvider(StrEnum):
    JIRA = "JIRA"
    GITHUB = "GITHUB"
