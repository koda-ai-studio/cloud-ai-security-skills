# Kubernetes privilege-escalation query pack

Run the [Kubernetes privilege-escalation rules](../../skills/detection/detect-privilege-escalation-k8s/SKILL.md)
in Snowflake or Databricks SQL. Both dialects read normalized OCSF events and
return OCSF-compatible findings. Normalize raw Kubernetes audit logs first.

## Input contract

The shipped SQL files expect a pre-existing table or view containing one OCSF 1.8 event per row:

- `snowflake.sql`: `raw_json VARIANT`
- `databricks.sql`: `raw_json STRING`

Minimum event family:
- API Activity (`6003`) for normalized Kubernetes audit events

The pack implements the same four rule families as the Python detector:
- service-account secret enumeration + read (`T1552.007`)
- service-account pod exec (`T1611`)
- non-admin RBAC self-grant (`T1098`)
- service-account token self-grant (`T1550.001`)

The same Rule 1 correlation window is used:
- `300` seconds / 5 minutes

## Run

**Snowflake.** Set the session variables, then run [snowflake.sql](./snowflake.sql).

```sql
SET source_table = 'K8S_AUDIT_OCSF';
SET lookback_hours = 24;
```

**Databricks.** Before running [databricks.sql](./databricks.sql), replace
`${source_table}` with a trusted table or view identifier and `${lookback_hours}`
with a positive integer such as `24`. Never substitute values from event data.

If your column is not named `raw_json`, create a small view that aliases it:

```sql
CREATE OR REPLACE VIEW K8S_AUDIT_OCSF AS
SELECT payload AS raw_json
FROM RAW_K8S_AUDIT;
```

## Output contract

The query returns one row per deterministic finding with:
- stable `finding_uid` / `event_uid`
- `rule_name`
- ATT&CK `T1552.007`, `T1611`, `T1098`, or `T1550.001`
- `finding_json` as an OCSF-compatible Detection Finding object

The locked output columns and types are listed in:
- [`golden/expected_columns.json`](./golden/expected_columns.json)
- [`golden/expected_column_types.json`](./golden/expected_column_types.json)
- [`golden/expected_column_types_databricks.json`](./golden/expected_column_types_databricks.json) for Databricks

## Notes

- This pack keeps the data in the warehouse, but the detection logic stays aligned with the shipped Python skill.
- The SQL is intentionally explicit so operators can audit each rule directly.
- This pack is read-only. Persisting findings is a separate step, for example through `sink-snowflake-jsonl`.
