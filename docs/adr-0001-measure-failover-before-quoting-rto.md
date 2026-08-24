# ADR 0001 — Measure failover before you quote RTO

## Status

Accepted.

## Context

"Multi-region" is a popular slide. The usual claim is active-active with
a 30-second RTO. The usual implementation is a failover DNS record, a
health check measured in tens of seconds, a TTL of 60, and a standby
that has never served a user. Recursors and application caches make the
real client recovery longer than the record's TTL.

`backup-restore-gameday` times a restore. It does not time a client
finding a second origin. Applying this lab to AWS would add cost and a
cloud-shaped story without changing the thesis: **RTO is what a cached
client measured, not what the console showed.**

## Decision

1. **Failover is the proof.** The game day stops the primary origin and
   waits until a client that honours TTL reads the standby.
2. **Time this run. Leave production blank.** The watcher prints
   `LAB_RTO_SECONDS` from `time.perf_counter()`. `PROD_RTO` and
   `PROD_MONTHLY_COST` stay `[FILL IN]`.
3. **Local DNS analog, not AWS.** Compose services + a resolver process.
   Terraform under `terraform/` is a diagram (locals/outputs). There is
   no `provider "aws"` and no apply step.
4. **Active-passive, static/read.** One answer at a time. A write path
   in two regions is a different design and a different invoice.
5. **Reject the 30-second fairy tale.** A production-shaped recipe
   (30s interval × 3 + 60s TTL) has a floor around 150 seconds. Code in
   `rto.py` states that inequality so a slide cannot outrun the math.

## Consequences

- A recruiter can run `make gameday` and watch region-b take the
  answer after region-a dies.
- Nobody can honestly copy the lab timing onto a production SLO slide
  without running the same ritual against the real system.
- Cost stays visible: a second region has a monthly price even when it
  is idle. That price is `[FILL IN]` until someone pastes a bill.
- Global accelerator, anycast, or an already-warm connection pool can
  be faster than DNS. They are not this lab, and they are not free.

## Rejected alternatives

- **README claim without a timer.** Forbidden. A number that is not
  printed by the failover of this run is a slide.
- **Apply two regions on AWS as the first artifact.** Forbidden by the
  brief and by cost. The ritual (two origins, health + TTL, timed
  client recovery, blank production fields) is what this repo exists
  to show.
- **Active-active with a 30-second RTO as the advertised design.**
  False for DNS failover. Expensive and still unproven for a write
  path we do not have.
- **Resolver-only timing.** The control plane flipping is not RTO.
  Users cache.
