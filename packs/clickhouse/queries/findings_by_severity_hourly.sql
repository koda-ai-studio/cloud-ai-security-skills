-- Count inserted findings across all tenants in the last 168 completed hours.
SELECT
    bucket_hour,
    severity,
    sum(finding_count) AS findings
FROM security.findings_by_rule_hourly
WHERE bucket_hour >= toStartOfHour(now()) - INTERVAL 168 HOUR
  AND bucket_hour < toStartOfHour(now())
GROUP BY bucket_hour, severity
ORDER BY bucket_hour, severity
