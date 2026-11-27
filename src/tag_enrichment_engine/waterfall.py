from typing import Dict, Tuple

ACTIVE_WORKDAY_COST_CENTERS = {
    "CC-1042": {"bu": "Retail Banking", "owner": "vp.retail@enterprise.io", "status": "ACTIVE"},
    "CC-2088": {"bu": "Capital Markets", "owner": "vp.markets@enterprise.io", "status": "ACTIVE"},
    "CC-3015": {"bu": "Wealth Management", "owner": "vp.wealth@enterprise.io", "status": "ACTIVE"},
    "CC-9900": {"bu": "Enterprise Shared Backbone", "owner": "vp.platform@enterprise.io", "status": "SHARED_POOL"},
    "CC-9999": {"bu": "Executive Suspense Overhead", "owner": "cio.office@enterprise.io", "status": "SUSPENSE_PENALTY"}
}

RETIRED_COST_CENTER_REMAP = {
    "CC-0409": "CC-1042"
}

SUBACCOUNT_OWNERSHIP_MAP = {
    "aws-acct-markets-prod": "CC-2088",
    "azure-sub-wealth-prod": "CC-3015",
    "gcp-prj-retail-prod": "CC-1042"
}

CMDB_RESOURCE_LINEAGE = {
    "arn:aws:rds:us-east-1:111122223333:db:legacy-core-01": "CC-1042"
}

def resolve_cost_center(focus_row: Dict) -> Tuple[str, str]:
    """Executes the 5-Tier Retrospective Tag Inheritance Waterfall to guarantee 100% attribution."""
    tags = focus_row.get("Tags", {})
    raw_cc = tags.get("CostCenter", "").strip()

    # Remap retired Workday cost centers automatically
    if raw_cc in RETIRED_COST_CENTER_REMAP:
        return RETIRED_COST_CENTER_REMAP[raw_cc], "TIER_1B_WORKDAY_REORG_REMAP"

    # Tier 1: Direct Native Resource Tag validated against Workday
    if raw_cc in ACTIVE_WORKDAY_COST_CENTERS:
        return raw_cc, "TIER_1_NATIVE_RESOURCE_TAG"

    # Tier 2: Kubernetes Namespace / Pod Label Attribution
    k8s_cc = tags.get("k8s_namespace_cost_center", "").strip()
    if k8s_cc in ACTIVE_WORKDAY_COST_CENTERS:
        return k8s_cc, "TIER_2_KUBERNETES_OPENCOST_LABEL"

    # Tier 3: Account / Subscription / Project Hierarchy Inheritance
    sub_acct = focus_row.get("SubAccountId", "")
    if sub_acct in SUBACCOUNT_OWNERSHIP_MAP:
        return SUBACCOUNT_OWNERSHIP_MAP[sub_acct], "TIER_3_SUBACCOUNT_HIERARCHY"

    # Tier 4: Terraform State & ServiceNow CMDB Reverse Lineage
    res_id = focus_row.get("ResourceId", "")
    if res_id in CMDB_RESOURCE_LINEAGE:
        return CMDB_RESOURCE_LINEAGE[res_id], "TIER_4_CMDB_TERRAFORM_LINEAGE"

    # Tier 5: Executive Suspense Pool Penalty (0% Unallocated Spend)
    return "CC-9999", "TIER_5_EXECUTIVE_SUSPENSE_PENALTY"
