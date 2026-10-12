-- 001_example_synthetic_rca.sql
-- One illustrative synthetic RCA. Replace/extend with the real generated set.
-- The affected_files reference files that must exist in sample_repo/.

INSERT INTO indexed_documents
    (source_type, external_id, title, body, source_url, affected_files, synthetic, content_hash)
VALUES
    (
        'RCA',
        'PAY-108',
        'PAY-108 coupon and discount ordering',
        E'Symptom: Totals were larger than expected when a percentage coupon and a percentage '
        'discount were combined.\n'
        'Root cause: The coupon was computed against the original subtotal instead of the amount '
        'remaining after the discount.\n'
        'Affected files and functions: shop/pricing.py apply_discount, apply_coupon, calculate_total.\n'
        'Fix: Compute the coupon on the discounted amount.\n'
        'How it was detected: A unit test combining a discount and a coupon failed.\n'
        'Prevention: Order-of-operations tests for promotions.',
        'confluence://RCA/PAY-108',
        ARRAY['shop/pricing.py'],
        true,
        'seed-pay-108-v1'
    )
ON CONFLICT (source_type, external_id) DO NOTHING;
