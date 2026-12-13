#!/usr/bin/env python3
"""Generate SIMULATED call-quality metrics for two SBC trunks.

No real calls are involved. The data imitates what a monitoring tool such as
AudioCodes OVOC or the Teams Call Quality Dashboard would show, so the
dashboard and anomaly logic can be built and tested end to end.

Usage:
    python scripts/generate_metrics.py [--out dashboard/data/metrics.json] [--seed N]
"""
from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

TRUNKS = ["sbc-primary", "sbc-secondary"]
INTERVAL_MINUTES = 15
HOURS = 24

# Thresholds loosely based on common voice-quality guidance (G.114 / Microsoft
# network planning docs). Tune for your own environment.
THRESHOLDS = {
    "packet_loss_pct": 1.0,
    "jitter_ms": 30.0,
    "failed_call_pct": 5.0,
    "mos_min": 3.6,
}


def mos_from(packet_loss: float, jitter: float) -> float:
    """Very rough MOS estimate: starts at 4.4 and loses points for loss and jitter."""
    score = 4.4 - 0.35 * packet_loss - 0.012 * jitter
    return round(max(1.0, min(4.5, score)), 2)


def generate(now: datetime, seed: int) -> dict:
    rng = random.Random(seed)
    start = now.replace(minute=0, second=0, microsecond=0) - timedelta(hours=HOURS)
    steps = HOURS * 60 // INTERVAL_MINUTES

    # Pick one trunk and a window to degrade, so the dashboard always has a story.
    bad_trunk = rng.choice(TRUNKS)
    bad_start = rng.randint(steps // 3, steps - 12)
    bad_len = rng.randint(4, 9)

    series = []
    for trunk in TRUNKS:
        for i in range(steps):
            ts = start + timedelta(minutes=INTERVAL_MINUTES * i)
            hour = ts.hour
            # Office-hours call volume curve (UTC-agnostic, just a shape).
            load = max(0.05, 1 - abs(hour - 13) / 9)
            calls = int(rng.gauss(60 * load, 5)) + 2
            calls = max(calls, 1)

            loss = max(0.0, rng.gauss(0.25, 0.12))
            jitter = max(1.0, rng.gauss(8, 2.5))
            failed_pct = max(0.0, rng.gauss(1.0, 0.6))

            degraded = trunk == bad_trunk and bad_start <= i < bad_start + bad_len
            if degraded:
                loss += rng.uniform(1.5, 4.0)
                jitter += rng.uniform(25, 55)
                failed_pct += rng.uniform(4, 12)

            failed = min(calls, round(calls * failed_pct / 100))
            series.append(
                {
                    "ts": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "trunk": trunk,
                    "calls": calls,
                    "failed_calls": failed,
                    "packet_loss_pct": round(loss, 2),
                    "jitter_ms": round(jitter, 1),
                    "mos": mos_from(loss, jitter),
                }
            )

    return {
        "simulated": True,
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "interval_minutes": INTERVAL_MINUTES,
        "thresholds": THRESHOLDS,
        "trunks": TRUNKS,
        "series": series,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="dashboard/data/metrics.json")
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    now = datetime.now(timezone.utc)
    # Default seed changes every hour so scheduled runs show fresh data.
    seed = args.seed if args.seed is not None else int(now.strftime("%Y%m%d%H"))
    data = generate(now, seed)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {len(data['series'])} points to {out} (seed={seed})")


if __name__ == "__main__":
    main()
