from typing import Dict, List

def allocate_cents_largest_remainder(total_cents: int, weights: Dict[str, float]) -> Dict[str, int]:
    """Splits integer cents across CostCenters with zero rounding drift using largest-remainder reconciliation."""
    if not weights:
        return {"CC-9999": total_cents}
    weight_sum = sum(weights.values())
    if weight_sum <= 0:
        return {"CC-9999": total_cents}

    exact_shares = {cc: (total_cents * w) / weight_sum for cc, w in weights.items()}
    floored = {cc: int(val) for cc, val in exact_shares.items()}
    remainder = total_cents - sum(floored.values())

    # Distribute remaining cents to the largest fractional remainders deterministically
    ranked = sorted(exact_shares.keys(), key=lambda cc: (exact_shares[cc] - floored[cc], cc), reverse=True)
    for i in range(remainder):
        floored[ranked[i % len(ranked)]] += 1

    return floored

def expand_attributed_rows(focus_rows: List[Dict], resolver_fn) -> List[Dict]:
    """Resolves direct tags and splits shared pools (CC-9900) by OpenCost/NetFlow telemetry weights."""
    ledger_lines = []
    for row in focus_rows:
        cc, tier = resolver_fn(row)
        cost_cents = row["EffectiveCostCents"]
        if cc == "CC-9900":
            weights = row.get("TelemetryWeights") or {"CC-1042": 0.462, "CC-2088": 0.338, "CC-3015": 0.200}
            splits = allocate_cents_largest_remainder(cost_cents, weights)
            for target_cc, split_cents in splits.items():
                ledger_lines.append({
                    "ProviderName": row["ProviderName"],
                    "ResourceId": row["ResourceId"],
                    "ServiceName": row["ServiceName"],
                    "CostCenter": target_cc,
                    "AttributionTier": "SHARED_TELEMETRY_SPLIT",
                    "AllocatedCents": split_cents
                })
        else:
            ledger_lines.append({
                "ProviderName": row["ProviderName"],
                "ResourceId": row["ResourceId"],
                "ServiceName": row["ServiceName"],
                "CostCenter": cc,
                "AttributionTier": tier,
                "AllocatedCents": cost_cents
            })
    return ledger_lines
