.PHONY: demo test verify lint clean

demo:
	python3 src/erp_journal_emitter/chargeback_pipeline.py --period 2026-11 --clouds aws,azure,gcp

test:
	python3 -m unittest discover -s tests -p "test_*.py" -v

verify:
	python3 src/merkle_audit_ledger/financial_verifier.py --ledger evidence/sap-journals/latest_chargeback_ledger.json

lint:
	python3 -m py_compile src/focus_normalizer/normalizer.py src/tag_enrichment_engine/waterfall.py src/shared_cost_allocator/splitter.py src/erp_journal_emitter/chargeback_pipeline.py src/anomaly_circuit_breaker/detector.py src/merkle_audit_ledger/financial_verifier.py

clean:
	rm -rf __pycache__ */__pycache__ */*/__pycache__
