# Runbook — multi-region failover game day

**You are drilling DNS failover. Start here.** This is not a SEV1 page.
Paging and severity live in `incident-runbooks`. Restore of an empty
standby lives in `backup-restore-gameday`. This page is the failover
ritual only.

Lab stack: `region-a` (primary origin), `region-b` (standby origin),
`resolver` (health checks + TTL answer). Credentials and ports in
`docker-compose.yml` are for this laptop.

Production RTO on this page: **[FILL IN]**.
Production monthly cost on this page: **[FILL IN]**.

---

## 0. Preconditions

- Docker is running.
- You can afford `docker compose down -v` on **this** project. It wipes
  the lab containers, not your other stacks.
- The standby already has the same static object. If it does not, stop.
  That is a restore, not a failover.

```bash
make gameday
```

That is the happy path. The steps below are what the script does, so you
can run a piece when the full loop is the wrong move.

---

## 1. Is the primary the answer?

A second region that has never been in the answer is decoration.

```bash
curl -sS http://127.0.0.1:18180/resolve
curl -sS http://127.0.0.1:18181/asset
```

You want `region` = `a` on both. If the resolver already answers `b`,
stop. The primary is not the system under test.

---

## 2. Declare the disaster

The lab stops `region-a`. Production is a region outage, a bad deploy in
one AZ set, or a health-check that goes red — pick the one you have
practiced.

```bash
./scripts/fail.sh
```

After this, `http://127.0.0.1:18181/asset` fails. The resolver still
answers `a` until the unhealthy threshold. Cached clients still use `a`
until TTL expires. That is the start of the RTO clock.

---

## 3. Wait for a cached client to land on the standby

```bash
python3 -m failover_lab watch \
  --resolve http://127.0.0.1:18180/resolve \
  --map a=http://127.0.0.1:18181 \
  --map b=http://127.0.0.1:18182 \
  --expect-region b \
  --out var/failover.json
```

The watcher:

1. Caches `/resolve` for the advertised TTL (lab default: 2 seconds).
2. Fetches `/asset` on the **cached** origin, not the authoritative one.
3. Stops when the body is region `b`.
4. Writes wall-clock `lab_rto_seconds` from `time.perf_counter()`.

If the watcher times out, you did not fail over. A green health-check
dashboard is irrelevant.

---

## 4. What "done" means

| Check | Pass |
|---|---|
| Baseline | `/resolve` and `/asset` are region `a` |
| Disaster | region-a `/asset` is down |
| Failover | cached client receives region `b` |
| Report | `lab-report.json` has lab timings and blank production fields |
| Fairy tale | no production field says 30 seconds |

The gap between "resolver flipped" and "client recovered" is the TTL
lesson. If you only watch the resolver, you are timing the control
plane, not the user.

---

## 5. After a production failover

Write the numbers the **production** drill printed, on the date you ran
it, in the ticket or the case study — not in this README as folklore.

```
PROD_RTO=[FILL IN]
PROD_MONTHLY_COST=[FILL IN]
```

Then decide whether a lower TTL, a shorter health check, a warm
standby, or *not* being multi-region is the next control. Do not lower
the advertised RTO because the last health check was green.

The invoice is part of the architecture. A second region you never fail
over to is a standing charge with no RTO.

---

## What this runbook is not

- Not a SEV1/SEV2 comms tree. See `incident-runbooks`.
- Not a restore cookbook. See `backup-restore-gameday`.
- Not permission to `terraform apply` this diagram onto AWS.
- Not a claim of active-active or a 30-second RTO.
