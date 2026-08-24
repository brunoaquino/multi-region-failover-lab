# Topology sketch. There is no cloud provider.
# Do not apply this to AWS. The proof is `make gameday` on a laptop.

terraform {
  required_version = ">= 1.5.0"
}

locals {
  thesis          = "active-passive DNS failover for a static/read origin"
  forbidden_claim = "active-active with 30s RTO"

  topology = {
    primary = {
      name   = "region-a"
      role   = "primary origin"
      analog = "compose service region-a"
    }
    standby = {
      name   = "region-b"
      role   = "warm standby origin"
      analog = "compose service region-b"
    }
    dns = {
      record_type              = "failover"
      ttl_seconds_lab          = 2
      ttl_seconds_typical      = 60
      health_interval_lab      = 1
      health_interval_typical  = 30
      unhealthy_threshold      = 2
      unhealthy_threshold_typical = 3
      analog                   = "compose service resolver"
    }
  }

  rto_budget = {
    detection     = "health_interval * unhealthy_threshold"
    client_cache  = "remaining TTL (worst case = full TTL)"
    recursive_dns = "not in this lab — often larger than TTL"
    lab           = "printed by make gameday"
    production    = "[FILL IN]"
  }

  monthly_cost = {
    lab        = 0
    production = "[FILL IN]"
    drivers = [
      "idle standby compute",
      "cross-region replica or object copy",
      "second load balancer",
      "health-check queries",
      "egress on the failover path",
    ]
  }
}

output "diagram" {
  value       = local.topology
  description = "Two origins and a failover DNS analog. Not a cloud apply."
}

output "thesis" {
  value = local.thesis
}

output "forbidden_claim" {
  value = local.forbidden_claim
}

output "production_rto" {
  value       = "[FILL IN]"
  description = "Blank until a production failover is timed from a caching client."
}

output "production_monthly_cost" {
  value       = "[FILL IN]"
  description = "Blank until someone pastes the standby-region invoice."
}
