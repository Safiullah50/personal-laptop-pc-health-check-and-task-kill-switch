"""Collect a one-shot snapshot of laptop health metrics."""

from __future__ import annotations

import platform
import time
from datetime import datetime, timezone
from typing import Any

import psutil

# BatteryStatus (Win32_Battery): 1=discharging, 2=AC, 3=fully charged, ...
_BATTERY_STATUS = {
    1: "Discharging",
    2: "AC / Charging",
    3: "Fully charged",
    4: "Low",
    5: "Critical",
    6: "Charging",
    7: "Charging / High",
    8: "Charging / Low",
    9: "Charging / Critical",
    10: "Undefined",
    11: "Partially charged",
}


def _bytes_to_gb(value: int | float) -> float:
    return round(float(value) / (1024**3), 2)


def _cpu_info() -> dict[str, Any]:
    freq = psutil.cpu_freq()
    return {
        "percent": round(psutil.cpu_percent(interval=0.3), 1),
        "logical_cpus": psutil.cpu_count(logical=True) or 0,
        "physical_cpus": psutil.cpu_count(logical=False) or 0,
        "freq_mhz": round(freq.current, 0) if freq else None,
    }


def _ram_info() -> dict[str, Any]:
    vm = psutil.virtual_memory()
    return {
        "total_gb": _bytes_to_gb(vm.total),
        "used_gb": _bytes_to_gb(vm.used),
        "available_gb": _bytes_to_gb(vm.available),
        "percent": round(vm.percent, 1),
    }


def _commit_info() -> dict[str, Any]:
    """Approximate Windows commit charge using virtual memory stats."""
    sm = psutil.swap_memory()
    vm = psutil.virtual_memory()
    # Commit ≈ physical + pagefile in use (best-effort portable view)
    total = vm.total + sm.total
    used = (vm.total - vm.available) + sm.used
    percent = round((used / total) * 100, 1) if total else 0.0

    wmi_data = _windows_commit_wmi()
    if wmi_data:
        return wmi_data

    return {
        "total_gb": _bytes_to_gb(total),
        "used_gb": _bytes_to_gb(used),
        "free_gb": _bytes_to_gb(max(total - used, 0)),
        "percent": percent,
        "source": "psutil_estimate",
    }


def _windows_commit_wmi() -> dict[str, Any] | None:
    if platform.system() != "Windows":
        return None
    try:
        import wmi  # type: ignore

        os_info = wmi.WMI().Win32_OperatingSystem()[0]
        total_kb = int(os_info.TotalVirtualMemorySize)
        free_kb = int(os_info.FreeVirtualMemory)
        used_kb = total_kb - free_kb
        percent = round((used_kb / total_kb) * 100, 1) if total_kb else 0.0
        return {
            "total_gb": round(total_kb / (1024**2), 2),
            "used_gb": round(used_kb / (1024**2), 2),
            "free_gb": round(free_kb / (1024**2), 2),
            "percent": percent,
            "source": "wmi",
        }
    except Exception:
        return None


def _disk_info() -> list[dict[str, Any]]:
    disks: list[dict[str, Any]] = []
    for part in psutil.disk_partitions(all=False):
        if not part.fstype:
            continue
        # Skip odd/cdrom mounts
        opts = (part.opts or "").lower()
        if "cdrom" in opts or "removable" in opts:
            continue
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except (PermissionError, OSError):
            continue
        disks.append(
            {
                "device": part.device,
                "mountpoint": part.mountpoint,
                "fstype": part.fstype,
                "total_gb": _bytes_to_gb(usage.total),
                "used_gb": _bytes_to_gb(usage.used),
                "free_gb": _bytes_to_gb(usage.free),
                "percent": round(usage.percent, 1),
            }
        )
    return disks


def _primary_disk_percent(disks: list[dict[str, Any]]) -> float:
    if not disks:
        return 0.0
    for d in disks:
        mp = d["mountpoint"].rstrip("\\/")
        if mp.upper() in {"C:", "C"} or mp == "/":
            return float(d["percent"])
    return float(disks[0]["percent"])


def _battery_info() -> dict[str, Any]:
    bat = psutil.sensors_battery()
    base = {
        "percent": None,
        "plugged_in": None,
        "secs_left": None,
        "status_text": "No battery",
    }
    if bat is None:
        # Try WMI for laptops where psutil returns None
        wmi_bat = _windows_battery_wmi()
        return wmi_bat or base

    status = "AC / Charging" if bat.power_plugged else "Discharging"
    return {
        "percent": round(bat.percent, 0) if bat.percent is not None else None,
        "plugged_in": bool(bat.power_plugged),
        "secs_left": bat.secsleft if bat.secsleft and bat.secsleft > 0 else None,
        "status_text": status,
    }


def _windows_battery_wmi() -> dict[str, Any] | None:
    if platform.system() != "Windows":
        return None
    try:
        import wmi  # type: ignore

        batteries = wmi.WMI().Win32_Battery()
        if not batteries:
            return None
        b = batteries[0]
        status_code = int(b.BatteryStatus) if b.BatteryStatus is not None else 10
        return {
            "percent": int(b.EstimatedChargeRemaining)
            if b.EstimatedChargeRemaining is not None
            else None,
            "plugged_in": status_code in {2, 6, 7, 8, 9},
            "secs_left": None,
            "status_text": _BATTERY_STATUS.get(status_code, f"Status {status_code}"),
        }
    except Exception:
        return None


def _uptime_info() -> dict[str, Any]:
    boot_ts = psutil.boot_time()
    boot_dt = datetime.fromtimestamp(boot_ts)
    hours = round((time.time() - boot_ts) / 3600, 1)
    return {
        "boot_time": boot_dt.isoformat(sep=" ", timespec="seconds"),
        "uptime_hours": hours,
    }


def _process_rows(limit: int = 15) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rows: list[dict[str, Any]] = []
    for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"]):
        try:
            info = proc.info
            mem = info.get("memory_info")
            rss = mem.rss if mem else 0
            rows.append(
                {
                    "pid": info.get("pid"),
                    "name": info.get("name") or "?",
                    "cpu_percent": round(float(info.get("cpu_percent") or 0.0), 1),
                    "mem_mb": round(rss / (1024**2), 1),
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    by_mem = sorted(rows, key=lambda r: r["mem_mb"], reverse=True)[:limit]
    by_cpu = sorted(rows, key=lambda r: r["cpu_percent"], reverse=True)[:limit]
    return by_mem, by_cpu


def _grouped_apps(limit: int = 12) -> list[dict[str, Any]]:
    groups: dict[str, dict[str, Any]] = {}
    for proc in psutil.process_iter(["name", "cpu_percent", "memory_info"]):
        try:
            info = proc.info
            name = info.get("name") or "?"
            mem = info.get("memory_info")
            rss = mem.rss if mem else 0
            g = groups.setdefault(
                name, {"name": name, "count": 0, "mem_mb": 0.0, "cpu_percent": 0.0}
            )
            g["count"] += 1
            g["mem_mb"] += rss / (1024**2)
            g["cpu_percent"] += float(info.get("cpu_percent") or 0.0)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    out = []
    for g in groups.values():
        out.append(
            {
                "name": g["name"],
                "count": g["count"],
                "mem_mb": round(g["mem_mb"], 1),
                "cpu_percent": round(g["cpu_percent"], 1),
            }
        )
    out.sort(key=lambda r: r["mem_mb"], reverse=True)
    return out[:limit]


def collect() -> dict[str, Any]:
    """Return a full health snapshot used by the dashboard and notebook."""
    # Prime cpu_percent so a follow-up call in the same process is meaningful;
    # we already use interval=0.3 inside _cpu_info for a real reading.
    disks = _disk_info()
    by_mem, by_cpu = _process_rows()
    return {
        "ts": datetime.now(timezone.utc).isoformat(),
        "hostname": platform.node(),
        "os": f"{platform.system()} {platform.release()}",
        "cpu": _cpu_info(),
        "ram": _ram_info(),
        "commit": _commit_info(),
        "disks": disks,
        "disk_percent": _primary_disk_percent(disks),
        "battery": _battery_info(),
        "uptime": _uptime_info(),
        "top_by_memory": by_mem,
        "top_by_cpu": by_cpu,
        "apps": _grouped_apps(),
    }
