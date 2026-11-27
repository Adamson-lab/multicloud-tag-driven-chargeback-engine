import argparse
import json
from typing import Dict

def evaluate_spend_anomaly(cost_center: str, hourly_spend: float, baseline: float, env: str) -> Dict:
    spike_pct = ((hourly_spend - baseline) / baseline) * 100.0 if baseline > 0 else 0.0
    is_anomaly = spike_pct >= 150.0
    if not is_anomaly:
        action = "ALLOW_NORMAL_METERING"
    elif env in ("dev", "dev-sandbox", "qa"):
        action = "TRIGGER_SCP_BUDGET_QUARANTINE_AND_STOP_NONPROD_GPU"
    else:
        action = "PAGE_VP_FINOPS_AND_CISO_HOLD_GL_DISPUTE_FLAG"

    return {
        "cost_center": cost_center,
        "environment": env,
        "baseline_hourly_usd": baseline,
        "observed_hourly_usd": hourly_spend,
        "spike_pct": round(spike_pct, 2),
        "anomaly_detected": is_anomaly,
        "circuit_breaker_action": action
    }

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="FinOps Spend Anomaly Circuit Breaker")
    parser.add_argument("--cost-center", required=True)
    parser.add_argument("--hourly-spend", type=float, required=True)
    parser.add_argument("--baseline", type=float, required=True)
    parser.add_argument("--env", default="dev-sandbox")
    args = parser.parse_args()
    print(json.dumps(evaluate_spend_anomaly(args.cost_center, args.hourly_spend, args.baseline, args.env), indent=2))
