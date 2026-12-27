-- 0016_verification_status_blocked.sql
-- What: allow the BLOCKED verification verdict in investigations.verification_status.
-- Why: /verify can return VerificationStatus.BLOCKED when repository/test evidence
--       cannot be verified; the original CHECK constraint rejected it and caused
--       a 500 on live Postgres. This is additive: no existing rows are changed.
-- Backfill: none needed.

ALTER TABLE investigations
    DROP CONSTRAINT IF EXISTS investigations_verification_status_check;

ALTER TABLE investigations
    ADD CONSTRAINT investigations_verification_status_check
    CHECK (verification_status IS NULL OR verification_status IN
           ('VERIFIED', 'NOT_VERIFIED', 'NEEDS_REVIEW', 'BLOCKED'));
