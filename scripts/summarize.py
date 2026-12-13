#!/usr/bin/env python3
"""Detect anomalies in the metrics and write a short plain-English summary.

Two modes:
  * rules (default): deterministic, no network, no API key.
  * ai (optional): if ANTHROPIC_API_KEY is set, the detected anomalies are sent to
    the Anthropic API for a nicer write-up. If the call fails, rules mode is used.

The summary is generated at build time (GitHub Actions) and saved as JSON.
The public page never holds an API key.

Usage:
    python scripts/summarize.py [--metrics ...] [--out ...]
"""
from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

API_URL = "https://api.anthropic.com/v1/messages"
MODEL = os.environ.get("SUMMARY_MODEL", "claude-sonnet-5-5")


def find_anomalies(data: dict) -> list[dict]:
    """Group consecutive threshold breaches per trunk into incidents."""
    th = data["thresholds"]
    incidents: list[dict] = []
    for trunk in data["trunks"]:
        points = [p for p in data["series"] if p["trunk"] == trunk]
        current = None
        for p in points:
            failed_pct = 100 * p["failed_calls"] / p["calls"] if p["calls"] else 0
            reasons = []
            if p["packet_loss_pct"] > th["packet_loss_pct"]:
                reasons.append("packet loss")
            if p["jitter_ms"] > th["jitter_ms"]:
                reasons.append("jitter")
            if failed_pct > th["failed_call_pct"]:
                reasons.append("failed calls")
            if p["mos"] < th["mos_min"]:
                reasons.append("low MOS")

            if reasons:
                if current is None:
                    current = {
                        "trunk": trunk,
                        "start": p["ts"],
                        "end": p["ts"],
                        "reasons": set(),
                        "peak_loss": 0.0,
                        "peak_jitter": 0.0,
                        "worst_mos": 5.0,
                        "failed_calls": 0,
                    }
                current["end"] = p["ts"]
                current["reasons"].update(reasons)
                current["peak_loss"] = max(current["peak_loss"], p["packet_loss_pct"])
                current["peak_jitter"] = max(current["peak_jitter"], p["jitter_ms"])
                current["worst_mos"] = min(current["worst_mos"], p["mos"])
                current["failed_calls"] += p["failed_calls"]
            elif current is not None:
                incidents.append(current)
                current = None
        if current is not None:
            incidents.append(current)

    for inc in incidents:
        inc["reasons"] = sorted(inc["reasons"])
    return incidents


def likely_cause(inc: dict) -> str:
    r = set(inc["reasons"])
    if {"packet loss", "jitter"} <= r:
        return "network congestion or an unstable path between the SBC and the carrier or Microsoft edge"
    if "failed calls" in r and not ({"packet loss", "jitter"} & r):
        return "a signalling problem such as trunk registration, certificate or routing-rule issues"
    if "jitter" in r:
        return "variable network delay, often queueing or a QoS marking problem"
    return "network quality degradation on this trunk"


def rules_summary(data: dict, incidents: list[dict]) -> str:
    if not incidents:
        return "All trunks stayed within thresholds over the last 24 hours."
    lines = [f"{len(incidents)} incident(s) detected in the last 24 hours."]
    for inc in incidents:
        lines.append(
            f"{inc['trunk']}: {', '.join(inc['reasons'])} from {inc['start']} to {inc['end']} "
            f"(peak loss {inc['peak_loss']}%, peak jitter {inc['peak_jitter']} ms, "
            f"worst MOS {inc['worst_mos']}, {inc['failed_calls']} failed calls). "
            f"Likely cause: {likely_cause(inc)}."
        )
    lines.append("Suggested first step: compare both trunks and check the SBC and carrier-side logs for the window above.")
    return " ".join(lines)


def ai_summary(data: dict, incidents: list[dict], api_key: str) -> str | None:
    payload = {
        "model": MODEL,
        "max_tokens": 400,
        "messages": [
            {
                "role": "user",
                "content": (
                    "You are a voice-network engineer. Write a 3-4 sentence plain-English status "
                    "summary of these SIMULATED SBC trunk incidents for a dashboard. State the "
                    "likely cause and one next step. Do not invent facts beyond the data.\n\n"
                    f"Thresholds: {json.dumps(data['thresholds'])}\n"
                    f"Incidents: {json.dumps(incidents, default=list)}"
                ),
            }
        ],
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.load(resp)
        return body["content"][0]["text"].strip()
    except (urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError, TimeoutError) as exc:
        print(f"AI summary failed ({exc}); falling back to rules.")
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", default="dashboard/data/metrics.json")
    parser.add_argument("--out", default="dashboard/data/summary.json")
    args = parser.parse_args()

    data = json.loads(Path(args.metrics).read_text(encoding="utf-8"))
    incidents = find_anomalies(data)

    mode = "rules"
    text = None
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key and incidents:
        text = ai_summary(data, incidents, key)
        if text:
            mode = "ai"
    if text is None:
        text = rules_summary(data, incidents)

    out = {
        "generated_at": data["generated_at"],
        "mode": mode,
        "simulated": True,
        "incident_count": len(incidents),
        "incidents": incidents,
        "summary": text,
    }
    Path(args.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote summary ({mode} mode, {len(incidents)} incidents) to {args.out}")


if __name__ == "__main__":
    main()
