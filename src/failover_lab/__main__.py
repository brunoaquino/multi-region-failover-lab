"""CLI for baseline, cached-client watch, and the lab report."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from failover_lab.report import build_report, production_fields_are_blank
from failover_lab.watch import (
    LiveCache,
    WatchError,
    fetch_asset_region,
    read_resolve,
    wait_for_region,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="failover-lab")
    sub = parser.add_subparsers(dest="cmd", required=True)

    baseline = sub.add_parser("baseline", help="Confirm the answer is the primary")
    _add_common(baseline)
    baseline.add_argument("--expect-region", default="a")
    baseline.add_argument("--out", required=True)

    watch = sub.add_parser("watch", help="Cache TTL and wait for the standby")
    _add_common(watch)
    watch.add_argument("--expect-region", default="b")
    watch.add_argument("--timeout", type=float, default=30.0)
    watch.add_argument("--out", required=True)

    drill = sub.add_parser(
        "drill",
        help="Prime the TTL cache on the primary, kill it, wait for the standby",
    )
    _add_common(drill)
    drill.add_argument("--from-region", default="a")
    drill.add_argument("--to-region", default="b")
    drill.add_argument("--kill-cmd", required=True)
    drill.add_argument("--timeout", type=float, default=30.0)
    drill.add_argument("--out", required=True)

    report = sub.add_parser("report", help="Write lab-report.json with blank prod fields")
    report.add_argument("--baseline", required=True)
    report.add_argument("--failover", required=True)
    report.add_argument("--out", default="lab-report.json")

    args = parser.parse_args(argv)
    match args.cmd:
        case "baseline":
            return _baseline(args)
        case "watch":
            return _watch(args)
        case "drill":
            return _drill(args)
        case "report":
            return _report(args)
        case _ as unreachable:
            raise AssertionError(f"unhandled command: {unreachable}")


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--resolve", required=True)
    parser.add_argument(
        "--map",
        action="append",
        dest="maps",
        required=True,
        metavar="REGION=URL",
        help="Origin published on the host, e.g. a=http://127.0.0.1:18181",
    )
    parser.add_argument("--probe-timeout", type=float, default=1.0)


def _origins(maps: list[str]) -> dict[str, str]:
    origins: dict[str, str] = {}
    for item in maps:
        if "=" not in item:
            raise WatchError(f"expected REGION=URL, got {item!r}")
        region, url = item.split("=", 1)
        origins[region] = url
    return origins


def _baseline(args: argparse.Namespace) -> int:
    try:
        payload = read_resolve(args.resolve, args.probe_timeout)
        observed = wait_for_region(
            resolve_url=args.resolve,
            origins=_origins(args.maps),
            expect=args.expect_region,
            timeout=15.0,
            probe_timeout=args.probe_timeout,
        )
    except WatchError as exc:
        print(exc, file=sys.stderr)
        return 1
    if payload.get("region") != args.expect_region:
        print(
            f"resolver region is {payload.get('region')!r}, "
            f"expected {args.expect_region!r}",
            file=sys.stderr,
        )
        return 1
    record = {
        "region": observed["region"],
        "ttl_seconds": payload.get("ttl_seconds"),
        "health_interval_seconds": payload.get("health_interval_seconds"),
        "unhealthy_threshold": payload.get("unhealthy_threshold"),
    }
    Path(args.out).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"baseline region={record['region']} ttl={record['ttl_seconds']}", flush=True)
    return 0


def _asset_from_cache(
    cache: LiveCache,
    origins: dict[str, str],
    probe_timeout: float,
) -> str | None:
    answer = cache.lookup(time.monotonic())
    origin = origins.get(answer.region)
    if origin is None:
        raise WatchError(f"no origin mapped for region {answer.region!r}")
    return fetch_asset_region(origin, probe_timeout)


def _drill(args: argparse.Namespace) -> int:
    """Warm the cache on the primary so RTO includes remaining TTL."""
    origins = _origins(args.maps)
    cache = LiveCache(args.resolve, args.probe_timeout)
    try:
        primed = _asset_from_cache(cache, origins, args.probe_timeout)
        if primed != args.from_region:
            print(
                f"cache primed on {primed!r}, expected {args.from_region!r}",
                file=sys.stderr,
            )
            return 1
        started = time.perf_counter()
        subprocess.run(args.kill_cmd, check=True, shell=True)
        deadline = time.monotonic() + args.timeout
        last: str | None = primed
        while time.monotonic() < deadline:
            last = _asset_from_cache(cache, origins, args.probe_timeout)
            if last == args.to_region:
                elapsed = time.perf_counter() - started
                record = {
                    "region": last,
                    "lab_rto_seconds": round(elapsed, 3),
                    "ttl_seconds": cache.ttl_seconds,
                }
                Path(args.out).write_text(
                    json.dumps(record, indent=2) + "\n", encoding="utf-8"
                )
                print(
                    f"failover region={record['region']} "
                    f"LAB_RTO_SECONDS={record['lab_rto_seconds']}",
                    flush=True,
                )
                return 0
            time.sleep(0.1)
        print(
            f"did not observe region {args.to_region!r} within {args.timeout}s "
            f"(last asset region={last!r})",
            file=sys.stderr,
        )
        return 1
    except (WatchError, subprocess.CalledProcessError) as exc:
        print(exc, file=sys.stderr)
        return 1


def _watch(args: argparse.Namespace) -> int:
    started = time.perf_counter()
    try:
        observed = wait_for_region(
            resolve_url=args.resolve,
            origins=_origins(args.maps),
            expect=args.expect_region,
            timeout=args.timeout,
            probe_timeout=args.probe_timeout,
        )
    except WatchError as exc:
        print(exc, file=sys.stderr)
        return 1
    elapsed = time.perf_counter() - started
    record = {
        "region": observed["region"],
        "lab_rto_seconds": round(elapsed, 3),
        "ttl_seconds": observed["ttl_seconds"],
    }
    Path(args.out).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(
        f"failover region={record['region']} LAB_RTO_SECONDS={record['lab_rto_seconds']}",
        flush=True,
    )
    return 0


def _report(args: argparse.Namespace) -> int:
    baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
    failover = json.loads(Path(args.failover).read_text(encoding="utf-8"))
    report = build_report(
        lab_rto_seconds=float(failover["lab_rto_seconds"]),
        baseline_region=str(baseline["region"]),
        failover_region=str(failover["region"]),
        ttl_seconds=float(baseline["ttl_seconds"]),
        health_interval_seconds=float(baseline["health_interval_seconds"]),
        unhealthy_threshold=int(baseline["unhealthy_threshold"]),
    )
    assert production_fields_are_blank(report)
    out = Path(args.out)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"LAB_RTO_SECONDS={report['lab_rto_seconds']}")
    print(f"LAB_TTL_SECONDS={report['lab_ttl_seconds']}")
    print(f"LAB_HEALTH_INTERVAL_SECONDS={report['lab_health_interval_seconds']}")
    print(f"LAB_UNHEALTHY_THRESHOLD={report['lab_unhealthy_threshold']}")
    print(f"PROD_RTO={report['production_rto']}")
    print(f"PROD_MONTHLY_COST={report['production_monthly_cost']}")
    print(report["disclaimer"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
