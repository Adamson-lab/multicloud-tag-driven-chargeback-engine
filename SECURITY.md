# Security & Financial Ledger Integrity Policy

## Reporting a Vulnerability
Report security or financial integrity vulnerabilities privately to **Favour Ikeoluwa Adamson** (`favouradamson803@gmail.com`).

## Financial & Zero-Trust Controls
1. **Keyless Billing Ingestion:** All AWS CUR, Azure Cost Management, and GCP BigQuery exports are ingested via short-lived OIDC workload identities—zero static API keys.
2. **Penny-Exact Double-Entry Invariant:** Every generated SAP S/4HANA / Oracle GL batch enforces integer-cent equality (`sum(debits_cents) == sum(credits_cents)`).
3. **SOX 404 WORM Audit Trail:** Monthly financial Merkle roots are anchored across tri-cloud Object Lock storage.
