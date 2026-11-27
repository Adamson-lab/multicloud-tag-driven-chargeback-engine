package enterprise.finops.tags

default allow_resource_provision = false

required_tags := {"CostCenter", "AppID", "OwnerEmail", "Environment"}

allow_resource_provision if {
    missing := required_tags - {k | input.tags[k]}
    count(missing) == 0
    input.tags.CostCenter in input.workday_active_cost_centers
}
