# References — cspm-azure-cis-benchmark

## Standards implemented

- **CIS Microsoft Azure Foundations Benchmark v2.1** — https://www.cisecurity.org/benchmark/azure
- **NIST CSF 2.0** — https://www.nist.gov/cyberframework
- **ISO/IEC 27001:2022** — https://www.iso.org/standard/27001

The full v2.1 benchmark has 90+ controls. This skill implements **8
high-impact checks** covering Storage and Networking. Identity / Logging /
AI Foundry controls are tracked in the Roadmap section of
[`SKILL.md`](SKILL.md).

## Azure APIs read

| Section | Provider | Method | Why |
|---|---|---|---|
| Storage | `Microsoft.Storage` | `storageAccounts.list` | CMK encryption (CIS 2.1), HTTPS-only (CIS 2.2), public blob (CIS 2.3), network rules (CIS 2.4) |
| Networking | `Microsoft.Network` | `virtualNetworks.listAll`, `networkSecurityGroups.listAll`, `networkWatchers.listAll`, `flowLogs.list` | Unrestricted SSH/RDP (CIS 4.1, 4.2), NSG flow logs (CIS 4.3), Network Watcher regional coverage (CIS 4.4) |

## Read access

[Reader](https://learn.microsoft.com/en-us/azure/role-based-access-control/built-in-roles/general#reader)
covers management-plane reads. Key and secret expiration checks also need
[Key Vault data-plane metadata access](https://learn.microsoft.com/en-us/azure/key-vault/general/rbac-guide).
The checks list properties and do not retrieve secret values.

## SDKs

- [Azure SQL encryption settings](https://learn.microsoft.com/en-us/python/api/azure-mgmt-sql/azure.mgmt.sql.operations.transparentdataencryptionsoperations?view=azure-python) — the [current setting](https://learn.microsoft.com/en-us/rest/api/sql/transparent-data-encryptions/get?view=rest-sql-2023-08-01) is required for control 4.1.2.

- **azure-identity** — https://learn.microsoft.com/en-us/python/api/overview/azure/identity-readme
- **azure-mgmt-storage** — https://learn.microsoft.com/en-us/python/api/overview/azure/storage
- **azure-mgmt-network** — https://learn.microsoft.com/en-us/python/api/overview/azure/network
- **FlowLogsOperations.list** — https://learn.microsoft.com/en-us/python/api/azure-mgmt-network/azure.mgmt.network.operations.flowlogsoperations?view=azure-python

Authentication uses `DefaultAzureCredential`, so the skill works with
Azure CLI login (`az login`), managed identity, environment variables,
or Visual Studio Code credential without code changes.
