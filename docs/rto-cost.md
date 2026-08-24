# RTO and cost in this lab

These definitions are operational, not marketing.

| Term | Meaning here |
|---|---|
| **RTO** | Time from "the primary origin is gone" to "a TTL-caching client reads the standby". |
| **Detection** | `health_interval × unhealthy_threshold`. The resolver still answers the dead primary until this elapses. |
| **Client cache** | Remaining TTL. Worst case is the full TTL. This is why RTO ≠ detection. |
| **LAB_RTO_SECONDS** | Wall clock of the watcher on **this** machine, **this** run. |
| **PROD_RTO** | `[FILL IN]` until you fail over the **real** system from a client that caches DNS the way users do. |
| **PROD_MONTHLY_COST** | `[FILL IN]` until you paste the invoice for the standby region you actually run. |

## What the watcher times

RTO starts when `scripts/fail.sh` returns (region-a is stopping) and
ends when `/asset` on the **cached** origin returns region `b`.
Compose startup and the baseline probe are **outside** RTO.

The lab TTL is 2 seconds and the health check is 1s × 2 so CI finishes.
That is a deliberate lie about production speed, labelled `LAB_*`.

## A production-shaped floor

Classic public-DNS failover:

| Knob | Typical value |
|---|---|
| Health-check interval | 30s |
| Unhealthy threshold | 3 |
| Record TTL | 60s |
| **Detection + worst-case TTL** | **150s** |

`typical_public_dns_failover_seconds()` in `src/failover_lab/rto.py`
returns that floor. It is not a promise. Recursors, `nscd`,
`systemd-resolved`, browsers, and JVM caches often store the old
answer longer than the TTL. Measure those, or leave `PROD_RTO`
blank.

Claiming **30 seconds** against that recipe is the fairy tale this
repository exists to refuse.

## What you fill in after a real game day

After you fail over the production-shaped system (DNS failover, global
accelerator, anycast, or a runbook that changes a record by hand):

```
PROD_RTO=[FILL IN]              # seconds or minutes from THAT client
PROD_MONTHLY_COST=[FILL IN]     # idle standby + copy + LB + checks
```

Do not paste `LAB_*` into those fields. The disclaimer in
`lab-report.json` exists so that copy-paste fails a review.

Cost drivers to price on the real bill, not here:

- idle compute in the standby region
- cross-region replica or object copy
- second load balancer (or anycast)
- health-check volume
- egress on the day you actually fail over

A region you never fail over to still appears on the invoice.

## Related

`backup-restore-gameday` is the clock for "the standby has no data".
`incident-runbooks` is paging. This repository is only the client
finding the other origin.
