export type SourceType =
  | 'MANUAL'
  | 'JIRA'
  | 'GITHUB_ISSUE'
  | 'GITHUB_PR'
  | 'CONFLUENCE'
  | 'RCA'
  | 'SYNTHETIC'
  | 'BUGZILLA';

export type Severity = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW' | 'INFO';

export type InvestigationStatus =
  | 'PENDING'
  | 'RUNNING'
  | 'COMPLETED'
  | 'BLOCKED'
  | 'FAILED'
  | 'NEEDS_REVIEW';

export type StepStatus = 'PENDING' | 'RUNNING' | 'DONE' | 'FAILED' | 'SKIPPED';

export type TestOutcome = 'PASSED' | 'FAILED' | 'NOT_RUN' | 'INCONCLUSIVE';

export type VerificationStatus = 'VERIFIED' | 'NOT_VERIFIED' | 'NEEDS_REVIEW';

export type ReviewDecision = 'PENDING' | 'APPROVED' | 'REJECTED' | 'CHANGES_REQUESTED';

export type EvidenceType = 'HISTORY' | 'CODE' | 'TEST' | 'DOCUMENT';

export type HypothesisStatus = 'PROPOSED' | 'SUPPORTED' | 'CONTRADICTED' | 'UNKNOWN';
