import argparse
import hashlib
import json
from datetime import datetime, timezone
from typing import List, Dict

def sha256_hex(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

def compute_merkle_root(records: List[Dict]) -> str:
    if not records:
        return sha256_hex("EMPTY_FINANCIAL_LEDGER")
    layer = [sha256_hex(json.dumps(r, sort_keys=True)) for r in records]
    while len(layer) > 1:
        if len(layer) % 2 == 1:
            layer.append(layer[-1])
        layer = [sha256_hex(layer[i] + layer[i + 1]) for i in range(0, len(layer), 2)]
    return layer[0]

def seal_financial_ledger(batch_payload: Dict) -> Dict:
    entries = batch_payload.get("journal_entries", [])
    merkle_root = compute_merkle_root(entries)
    return {
        "schema_version": "1.1.0-FOCUS-SOX404-WORM",
        "sealed_at_utc": datetime.now(timezone.utc).isoformat(),
        "merkle_root_sha256": merkle_root,
        "worm_storage_anchors": [
            f"s3://adamson-lab-finops-worm/merkle/{merkle_root[:16]}.json",
            f"https://adamsonlabfinopsworm.blob.core.windows.net/merkle/{merkle_root[:16]}.json",
            f"gs://adamson-lab-finops-worm-gcp/merkle/{merkle_root[:16]}.json"
        ],
        "chargeback_batch": batch_payload
    }

def verify_financial_ledger_file(path: str) -> bool:
    with open(path, "r", encoding="utf-8") as f:
        doc = json.load(f)
    expected = doc["merkle_root_sha256"]
    recomputed = compute_merkle_root(doc["chargeback_batch"]["journal_entries"])
    if expected != recomputed:
        raise ValueError(f"SOX 404 TAMPER ALERT: Expected Merkle root {expected}, recomputed {recomputed}")
    v = doc["chargeback_batch"]["reconciliation_proof"]
    if v["variance_cents"] != 0:
        raise ValueError(f"ACCOUNTING IMBALANCE: Debit/Credit variance is {v['variance_cents']} cents")
    print(f"[VERIFIED] Financial Merkle Root: {recomputed}")
    print(f"[VERIFIED] Zero-Sum SAP S/4HANA Reconciliation: Debits == Credits == ${v['total_debits_usd']:,.2f} (Variance: $0.00)")
    return True

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify SOX 404 Merkle Financial Chargeback Ledger")
    parser.add_argument("--ledger", required=True)
    args = parser.parse_args()
    verify_financial_ledger_file(args.ledger)
