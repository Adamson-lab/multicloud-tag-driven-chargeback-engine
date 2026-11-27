import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../src")))

from erp_journal_emitter.chargeback_pipeline import run_chargeback_pipeline
from merkle_audit_ledger.financial_verifier import verify_financial_ledger_file
from anomaly_circuit_breaker.detector import evaluate_spend_anomaly
from shared_cost_allocator.splitter import allocate_cents_largest_remainder

class TestMulticloudChargebackControlPlane(unittest.TestCase):
    def test_end_to_end_zero_sum_sap_reconciliation_and_merkle_proof(self):
        ledger_path = os.path.join(os.path.dirname(__file__), "../../evidence/sap-journals/latest_chargeback_ledger.json")
        res = run_chargeback_pipeline(period="2026-11", clouds=["aws", "azure", "gcp"], output_path=ledger_path)
        proof = res["chargeback_batch"]["reconciliation_proof"]
        self.assertEqual(proof["variance_cents"], 0)
        self.assertEqual(proof["unallocated_spend_pct"], 0.0)
        self.assertTrue(verify_financial_ledger_file(ledger_path))

    def test_largest_remainder_penny_exact_split(self):
        splits = allocate_cents_largest_remainder(100, {"CC-1042": 1.0, "CC-2088": 1.0, "CC-3015": 1.0})
        self.assertEqual(sum(splits.values()), 100)

    def test_suspense_pool_penalty_assigned_to_rogue_untagged_resource(self):
        res = run_chargeback_pipeline(period="2026-11", clouds=["aws", "azure", "gcp"], output_path=None)
        entries = {e["cost_center"]: e for e in res["chargeback_batch"]["journal_entries"]}
        self.assertIn("CC-9999", entries)
        self.assertEqual(entries["CC-9999"]["amount_cents"], 1245000)

    def test_anomaly_circuit_breaker_quarantines_dev_sandbox_gpu_spike(self):
        res = evaluate_spend_anomaly("CC-7710", hourly_spend=18400.0, baseline=4180.0, env="dev-sandbox")
        self.assertTrue(res["anomaly_detected"])
        self.assertEqual(res["circuit_breaker_action"], "TRIGGER_SCP_BUDGET_QUARANTINE_AND_STOP_NONPROD_GPU")

if __name__ == "__main__":
    unittest.main()
