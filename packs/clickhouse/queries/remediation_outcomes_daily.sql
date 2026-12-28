-- Count inserted audit outcomes across all tenants, excluding the current day.
SELECT
    bucket_day,
    skill_name,
    remediation_state,
    sum(outcome_count) AS outcomes
FROM security.remediations_by_outcome_daily
WHERE bucket_day >= today() - INTERVAL 30 DAY
  AND bucket_day < today()
GROUP BY bucket_day, skill_name, remediation_state
ORDER BY bucket_day, skill_name, remediation_state
