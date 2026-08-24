# multi-region-failover-lab

**Game day: open [RUNBOOK.md](RUNBOOK.md) first.** That is the failover
drill. This README is the why.

A slide that says "active-active, 30-second RTO" is usually a DNS record
and a hope. This repository is the smallest drill I will put in front of
that slide: two local origins, a resolver that fails over the way public
DNS actually fails over (health checks, then TTL), a timed flip, and
production RTO **and** monthly cost left as `[FILL IN]`.

Bruno Carvalho de Aquino — architecture / SRE.

## Problem

Most "we are multi-region" statements I inherit are one of:

- two regions drawn on a slide, one of them never served a request
- Route 53 failover copied from a blog, TTL 60, health check 30 × 3,
  advertised as 30 seconds
- "active-active" that is a second origin and a CNAME, with no write path
  and no drill

`backup-restore-gameday` proves you can rebuild the data plane from an
object. It does not prove that clients will *find* a standby. Those are
different clocks. If the standby is empty, failover *is* a restore —
run that lab, not this one.

The missing piece is the **DNS / failover drill**: kill the primary
origin, wait until a client that caches TTL answers from the standby,
write the laptop number as `LAB_*`, and refuse to type a production RTO
or a production invoice until you have run the same ritual on the system
you sell.

## Constraints

- Local Docker Compose. No AWS account. Nothing in this repo is applied
  to AWS. The Terraform under `terraform/` is a **diagram** — locals and
  outputs, no `provider "aws"`.
- Active-passive for a **static / read** origin. Not a write path. Not
  multi-master. Not anycast.
- The resolver is a DNS analog: health checks, then a new answer, then
  clients that still use the cached one until TTL expires. That is why
  RTO is not "the second the health check fails".
- The report prints **this** run. `PROD_RTO` and `PROD_MONTHLY_COST`
  stay `[FILL IN]`.
- No invented production metric. A number that did not come out of the
  failover you just ran does not belong in the README.
- Complements `backup-restore-gameday`. Does not replace it. Does not
  claim active-active with a 30-second RTO.

## How the drill works

```
client caches resolver answer (TTL)
    → region-a serves /asset
    → docker compose stop region-a
    → health checks fail × threshold     ← detection
    → resolver answers region-b
    → client still hits region-a until TTL expires
    → next resolve + /asset from region-b  ← LAB_RTO_SECONDS
    → PROD_RTO=[FILL IN]
    → PROD_MONTHLY_COST=[FILL IN]
```

If the client reaches region-b without a cache miss, you did not model
DNS. You modeled a load balancer.

```
probe  →  resolver /resolve  →  cached origin
                │
                │  region-a stopped
                ▼
           detection (interval × threshold)
           + remaining TTL
                │
                ▼
           /asset from region-b
                │
                ▼
        lab-report.json
        LAB_* from this run
        PROD_* = [FILL IN]
```

## What is in here

| Path | Role |
|---|---|
| [RUNBOOK.md](RUNBOOK.md) | First page of the drill |
| [docs/rto-cost.md](docs/rto-cost.md) | What the numbers mean, and what they cost |
| [docs/adr-0001-measure-failover-before-quoting-rto.md](docs/adr-0001-measure-failover-before-quoting-rto.md) | Why a 30s slide is rejected |
| [terraform/](terraform/) | Topology diagram in HCL. Do not apply to AWS. |
| [docker-compose.yml](docker-compose.yml) | region-a, region-b, resolver |
| [scripts/gameday.sh](scripts/gameday.sh) | Full loop |
| [scripts/fail.sh](scripts/fail.sh) | Stop the primary origin |
| [src/failover_lab/](src/failover_lab/) | DNS cache, RTO bounds, report |
| [tests/](tests/) | Unit tests; no Docker required |

## Run the game day

```bash
make test      # DNS model, RTO bounds, report shape (no Docker)
make gameday   # compose + stop region-a + timed failover
```

`make gameday` wipes **this project's** compose volumes (`down -v`) and
recreates them. It does not touch other stacks.

Resolver on the host: `http://localhost:18180/resolve`.
region-a: `http://localhost:18181/asset`.
region-b: `http://localhost:18182/asset`.
Lab only.

The report prints lines like:

```
LAB_RTO_SECONDS=<printed by this run>
LAB_TTL_SECONDS=2
LAB_HEALTH_INTERVAL_SECONDS=1
LAB_UNHEALTHY_THRESHOLD=2
PROD_RTO=[FILL IN]
PROD_MONTHLY_COST=[FILL IN]
```

Those `LAB_*` values are a laptop, a 2-second TTL, and a local compose
file. They are not the RTO of a public zone. Recursors, browsers, and
JVM caches often ignore a low TTL. After you fail over the **real**
system, replace the `[FILL IN]` fields in the ticket — not by editing a
fantasy number into this README.

A common public-DNS recipe (30s health check × 3, 60s TTL) has an
order-of-magnitude floor around **150 seconds** before the client even
asks again. That is the opposite of a 30-second fairy tale. The function
that says so is in `src/failover_lab/rto.py`.

CI runs `make test` and `make gameday` so the failover path stays green.

## Production cost stays blank

The lab costs a laptop. A second region does not.

| Driver | This lab | Production |
|---|---|---|
| Standby compute (idle) | $0 | `[FILL IN]` |
| Replica / object copy across regions | none (same catalog fixture) | `[FILL IN]` |
| Second load balancer / anycast | none | `[FILL IN]` |
| Health-check queries | in-process | `[FILL IN]` |
| Egress on the failover path | none | `[FILL IN]` |
| **Monthly total** | $0 | **`[FILL IN]`** |

Active-active roughly doubles the compute line and still does not buy a
30-second RTO if DNS is the switch. Write the invoice you actually pay,
on the date you paid it.

## What this is not

- **Not AWS.** No account, no `provider "aws"`, no `terraform apply`
  against a cloud. The HCL is a diagram of the *idea*.
- **Not active-active.** Two origins, one answer at a time. A write
  path with conflict resolution is a different repository.
- **Not a 30-second RTO.** The lab TTL is 2 seconds so CI finishes.
  Public DNS is slower. Recursors are slower still.
- **Not a restore drill.** Empty standby → `backup-restore-gameday`.
- **Not a SEV1 comms tree.** Paging lives in `incident-runbooks`.
- **Not a promise that production fails over in N seconds or costs $N.**
  There is no production failover in this repository.

## What I would not do

- Quote "active-active with 30s RTO" unless the write path is active in
  both regions **and** a drill on the real system printed ~30 seconds
  from a client that caches DNS the way users do.
- Copy `LAB_RTO_SECONDS` onto a customer SLO.
- Advertise a TTL of 60 and a health check of 30 × 3 as a 30-second
  design.
- Call two idle regions "multi-region" when nobody has stopped the
  primary and watched a client recover.
- Fail over to a standby whose data you have never restored. That is
  the other game day.

## License

Apache-2.0. Copyright 2026 Bruno Carvalho de Aquino.
