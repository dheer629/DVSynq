"""Validate local Windows qualification records. No network, provider access or publishing."""
import argparse
import json
import math
from pathlib import Path

from dvsynq import __version__
from dvsynq.config import PROVIDERS


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate(provider_record, records):
    require(provider_record.get("platform") == "Windows" and provider_record.get("version") == __version__,
            "Provider checks must run on this Windows version of DVSynq")
    require(provider_record.get("live") is True, "A dry run cannot qualify live providers")
    results = provider_record.get("results", {})
    missing = [p for p in PROVIDERS if results.get(p) != "passed"]
    require(not missing, "Missing or unsuccessful inference checks: " + ", ".join(missing))
    require({"azure", "gemini", "openai"} <= set(provider_record.get("browser_accounts", [])),
            "Browser account checks are incomplete")
    require(provider_record.get("explicit_proxy") is True, "A configured proxy profile is required for this check")

    require(len(records) >= 3 and records[0]["event"] == "connected" and records[-1]["event"] == "completed",
            "Missing start, samples or completion marker")
    require(all(r["version"] == __version__ and r["platform"] == "Windows" and r["sessions"] == 100
                for r in records), "Run the candidate with 100 Windows lab sessions")
    samples = records[1:-1]
    elapsed = 0
    for number, row in enumerate(samples, 1):
        require(row["event"] == "sample" and row["cycle"] == number, "Unexpected or missing sample")
        require(0 <= row["elapsed_s"] - elapsed <= 330, "Sampling was interrupted")
        require(all(math.isfinite(row[k]) and row[k] >= 0 for k in ("max_ms", "p95_ms", "rss_mb")),
                "Invalid performance measurement")
        elapsed = row["elapsed_s"]
    require(elapsed >= 86400 and records[-1]["duration_s"] == elapsed, "Incomplete 24-hour run")
    require(records[-1]["probes"] == len(samples) * 100, "Unexpected probe total")
    return {"seconds": elapsed, "probes": records[-1]["probes"], "providers": len(PROVIDERS),
            "peak_rss_mb": max(r["rss_mb"] for r in samples),
            "rss_change_mb": round(samples[-1]["rss_mb"] - samples[0]["rss_mb"], 1),
            "worst_interval_p95_ms": max(r["p95_ms"] for r in samples)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("providers", type=Path)
    parser.add_argument("soak", type=Path)
    args = parser.parse_args()
    try:
        report = validate(json.loads(args.providers.read_text(encoding="utf-8")),
                          [json.loads(line) for line in args.soak.read_text(encoding="utf-8").splitlines()])
    except (ValueError, TypeError, OSError, KeyError, AttributeError) as exc:
        parser.exit(1, f"Evidence incomplete: {exc}\n")
    print(json.dumps(report, indent=2))
