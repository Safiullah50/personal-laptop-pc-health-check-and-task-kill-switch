"""Threshold-based health alerts."""

from __future__ import annotations

from typing import Any

DEFAULT_THRESHOLDS = {
    "ram_percent": 85.0,
    "commit_percent": 90.0,
    "cpu_percent": 85.0,
}


def evaluate_alerts(
    snapshot: dict[str, Any],
    thresholds: dict[str, float] | None = None,
) -> list[dict[str, Any]]:
    """Return a list of triggered alerts for the given snapshot."""
    t = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    alerts: list[dict[str, Any]] = []

    ram = float(snapshot["ram"]["percent"])
    if ram >= t["ram_percent"]:
        alerts.append(
            {
                "level": "warning" if ram < 95 else "critical",
                "code": "ram",
                "message": f"RAM usage high: {ram}% (threshold {t['ram_percent']}%)",
                "value": ram,
                "threshold": t["ram_percent"],
            }
        )

    commit = float(snapshot["commit"]["percent"])
    if commit >= t["commit_percent"]:
        alerts.append(
            {
                "level": "warning" if commit < 97 else "critical",
                "code": "commit",
                "message": (
                    f"Memory commit high: {commit}% "
                    f"(threshold {t['commit_percent']}%) — system may page to disk"
                ),
                "value": commit,
                "threshold": t["commit_percent"],
            }
        )

    cpu = float(snapshot["cpu"]["percent"])
    if cpu >= t["cpu_percent"]:
        alerts.append(
            {
                "level": "warning" if cpu < 95 else "critical",
                "code": "cpu",
                "message": f"CPU usage high: {cpu}% (threshold {t['cpu_percent']}%)",
                "value": cpu,
                "threshold": t["cpu_percent"],
            }
        )

    return alerts
