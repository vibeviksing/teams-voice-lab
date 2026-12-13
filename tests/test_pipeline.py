import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import generate_metrics as gm  # noqa: E402
import summarize as sm  # noqa: E402

NOW = datetime(2026, 12, 14, 10, 0, tzinfo=timezone.utc)


def test_schema_and_size():
    data = gm.generate(NOW, seed=1)
    assert data["simulated"] is True
    steps = gm.HOURS * 60 // gm.INTERVAL_MINUTES
    assert len(data["series"]) == steps * len(gm.TRUNKS)
    for p in data["series"]:
        assert {"ts", "trunk", "calls", "failed_calls", "packet_loss_pct", "jitter_ms", "mos"} <= p.keys()
        assert 1.0 <= p["mos"] <= 4.5
        assert 0 <= p["failed_calls"] <= p["calls"]


def test_same_seed_is_reproducible():
    assert gm.generate(NOW, seed=7) == gm.generate(NOW, seed=7)


def test_injected_incident_is_detected_across_seeds():
    for seed in range(20):
        data = gm.generate(NOW, seed=seed)
        incidents = sm.find_anomalies(data)
        assert incidents, f"seed {seed} produced no incident"
        assert all(i["reasons"] for i in incidents)


def test_clean_data_gives_clean_summary():
    data = gm.generate(NOW, seed=3)
    for p in data["series"]:
        p.update(packet_loss_pct=0.1, jitter_ms=5.0, failed_calls=0, mos=4.3)
    assert sm.find_anomalies(data) == []
    assert "within thresholds" in sm.rules_summary(data, [])


def test_summary_mentions_trunk_and_cause():
    data = gm.generate(NOW, seed=5)
    incidents = sm.find_anomalies(data)
    text = sm.rules_summary(data, incidents)
    assert incidents[0]["trunk"] in text
    assert "Likely cause" in text
