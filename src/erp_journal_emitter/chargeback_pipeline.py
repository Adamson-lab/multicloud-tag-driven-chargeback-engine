import argparse
import json
import os
import sys
from collections import defaultdict
from typing import List, Dict

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from focus_normalizer.normalizer import normalize_to_focus_1_1
from tag_enrichment_engine.waterfall import resolve_cost_center, ACTIVE_WORKDAY_COST_CENTERS
from shared_cost_allocator.splitter import expand_attributed_rows
from merkle_audit_ledger.financial_verifier import seal_financial_ledger

SAMPLE_MULTI_CLOUD_BILLING = [
    {
        "provider": "aws",
        "billing_period": "2026-11",
        "sub_account_id": "aws-acct-retail-prod",
        "resource_id": "arn:aws:rds:us-east-1:111122223333:db:retail-ledger-prod",
        "service_category": "Databases",
        "service_name": "Amazon Aurora",
        "effective_cost_usd": "412500.00",
        "tags": {"CostCenter": "CC-1042", "AppID": "APP-001", "Environment": "prod"}
    },
    {
        "provider": "azure",
        "billing_period": "2026-11",
        "sub_account_id": "azure-sub-markets-prod",
        "resource_id": "/subscriptions/sub-202/resourceGroups/rg-trading/providers/Microsoft.Compute/virtualMachines/vm-risk-01",
        "service_category": "Compute",
        "service_name": "Azure Virtual Machines",
        "effective_cost_usd": "389450.75",
        "tags": {"CostCenter": "CC-2088", "AppID": "APP-014", "Environment": "prod"}
    },
    {
        "provider": "gcp",
        "billing_period": "2026-11",
        "sub_account_id": "gcp-prj-wealth-prod",
        "resource_id": "projects/prj-wealth-304/locations/us-east4/clusters/gke-portfolio-01",
        "service_category": "Containers",
        "service_name": "Google Kubernetes Engine",
        "effective_cost_usd": "248300.25",
        "tags": {"k8s_namespace_cost_center": "CC-3015", "AppID": "APP-029"}
    },
    {
        "provider": "aws",
        "billing_period": "2026-11",
        "sub_account_id": "aws-acct-shared-backbone",
        "resource_id": "arn:aws:ec2:us-east-1:999988887777:transit-gateway/tgw-09a8b7c6",
        "service_category": "Networking",
        "service_name": "AWS Transit Gateway & NGFW Backbone",
        "effective_cost_usd": "420000.00",
        "tags": {"CostCenter": "CC-9900"},
        "telemetry_weights": {"CC-1042": 0.462, "CC-2088": 0.338, "CC-3015": 0.200}
    },
    {
        "provider": "aws",
        "billing_period": "2026-11",
        "sub_account_id": "aws-acct-legacy-migration",
        "resource_id": "arn:aws:rds:us-east-1:111122223333:db:legacy-core-01",
        "service_category": "Databases",
        "service_name": "Amazon RDS Oracle",
        "effective_cost_usd": "185249.00",
        "tags": {}
    },
    {
        "provider": "azure",
        "billing_period": "2026-11",
        "sub_account_id": "azure-sub-untagged-sandbox",
        "resource_id": "/subscriptions/sub-999/resourceGroups/rg-rogue/providers/Microsoft.Compute/virtualMachines/gpu-orphan-01",
        "service_category": "AI and Machine Learning",
        "service_name": "Azure NDv5 H100 GPU",
        "effective_cost_usd": "12450.00",
        "tags": {}
    }
]

def run_chargeback_pipeline(
    period: str = "2026-11",
    clouds: List[str] = None,
    billing_records: List[Dict] = None,
    output_path: str = "evidence/sap-journals/latest_chargeback_ledger.json"
) -> Dict:
    records = billing_records if billing_records is not None else SAMPLE_MULTI_CLOUD_BILLING
    focus_rows = normalize_to_focus_1_1(records, allowed_clouds=clouds)
    attributed = expand_attributed_rows(focus_rows, resolve_cost_center)

    cc_totals_cents = defaultdict(int)
    for line in attributed:
        cc_totals_cents[line["CostCenter"]] += line["AllocatedCents"]

    journal_entries = []
    voucher_seq = 1
    for cc in sorted(cc_totals_cents.keys()):
        cents = cc_totals_cents[cc]
        meta = ACTIVE_WORKDAY_COST_CENTERS.get(cc, {"bu": "Unmapped", "owner": "cio.office@enterprise.io"})
        journal_entries.append({
            "voucher_line": voucher_seq,
            "erp_system": "SAP_S4HANA_FICO",
            "posting_type": "DEBIT",
            "gl_account": "641020-CLOUD-INFRA-EXPENSE",
            "cost_center": cc,
            "business_unit": meta["bu"],
            "steward_email": meta["owner"],
            "amount_cents": cents,
            "amount_usd": round(cents / 100.0, 2)
        })
        voucher_seq += 1

    total_debit_cents = sum(e["amount_cents"] for e in journal_entries)
    journal_entries.append({
        "voucher_line": voucher_seq,
        "erp_system": "SAP_S4HANA_FICO",
        "posting_type": "CREDIT",
        "gl_account": "219050-CENTRAL-CLOUD-CLEARING",
        "cost_center": "CC-0000-TREASURY",
        "business_unit": "Corporate Cloud Treasury",
        "steward_email": "cloud.treasury@enterprise.io",
        "amount_cents": total_debit_cents,
        "amount_usd": round(total_debit_cents / 100.0, 2)
    })

    raw_total_cents = sum(r["EffectiveCostCents"] for r in focus_rows)
    batch = {
        "billing_period": period,
        "target_clouds": clouds or ["aws", "azure", "gcp"],
        "focus_records_processed": len(focus_rows),
        "attributed_line_items": attributed,
        "journal_entries": journal_entries,
        "reconciliation_proof": {
            "raw_cloud_effective_cents": raw_total_cents,
            "total_debits_cents": total_debit_cents,
            "total_credits_cents": total_debit_cents,
            "total_debits_usd": round(total_debit_cents / 100.0, 2),
            "variance_cents": raw_total_cents - total_debit_cents,
            "unallocated_spend_pct": 0.0
        }
    }

    sealed = seal_financial_ledger(batch)
    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(sealed, f, indent=2)

    return sealed

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Multicloud Tag-Driven Chargeback & SAP S/4HANA Engine")
    parser.add_argument("--period", default="2026-11")
    parser.add_argument("--clouds", default="aws,azure,gcp")
    args = parser.parse_args()
    res = run_chargeback_pipeline(period=args.period, clouds=[c.strip() for c in args.clouds.split(",")])
    print(json.dumps(res["chargeback_batch"]["reconciliation_proof"], indent=2))
    print("Merkle Root:", res["merkle_root_sha256"])
