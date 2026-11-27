from typing import List, Dict

def normalize_to_focus_1_1(raw_records: List[Dict], allowed_clouds: List[str] = None) -> List[Dict]:
    """Normalizes heterogeneous AWS CUR, Azure Cost Export, and GCP BigQuery rows into FinOps FOCUS 1.1."""
    normalized = []
    for rec in raw_records:
        provider = rec["provider"].lower()
        if allowed_clouds and provider not in allowed_clouds:
            continue
        effective_cents = int(round(float(rec["effective_cost_usd"]) * 100))
        billed_cents = int(round(float(rec.get("billed_cost_usd", rec["effective_cost_usd"])) * 100))
        normalized.append({
            "FocusVersion": "1.1",
            "ProviderName": provider.upper(),
            "BillingPeriod": rec["billing_period"],
            "SubAccountId": rec["sub_account_id"],
            "ResourceId": rec["resource_id"],
            "ServiceCategory": rec["service_category"],
            "ServiceName": rec["service_name"],
            "ChargeCategory": rec.get("charge_category", "Usage"),
            "BilledCostCents": billed_cents,
            "EffectiveCostCents": effective_cents,
            "Tags": dict(rec.get("tags", {})),
            "TelemetryWeights": dict(rec.get("telemetry_weights", {}))
        })
    return normalized
