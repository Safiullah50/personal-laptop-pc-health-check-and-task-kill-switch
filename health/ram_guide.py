"""Explain which apps use RAM, why, and whether closing them helps."""

from __future__ import annotations

from typing import Any

# Match against process name (case-insensitive). First match wins.
# priority: used when sorting advice (higher = show earlier among same mem).
APP_GUIDE: list[dict[str, Any]] = [
    {
        "id": "cursor",
        "label": "Cursor",
        "match": ("cursor.exe", "cursor"),
        "why": (
            "Cursor is an Electron/VS Code–based editor. Each window, extension, "
            "language server, and AI agent spawns extra processes that stay in RAM "
            "so indexing and chat stay fast."
        ),
        "close_when": (
            "Close extra Cursor windows/workspaces you are not using. "
            "Keep the one you are actively coding in."
        ),
        "safe_to_close": "partial",
        "priority": 100,
    },
    {
        "id": "chrome",
        "label": "Google Chrome",
        "match": ("chrome.exe", "chrome"),
        "why": (
            "Chrome isolates tabs and extensions in separate processes. "
            "Heavy sites (docs, video, dashboards) keep large caches in memory."
        ),
        "close_when": (
            "Close unused tabs and extensions, or quit Chrome if you are on Edge/Firefox instead. "
            "Big win when you have dozens of tabs."
        ),
        "safe_to_close": "yes",
        "priority": 90,
    },
    {
        "id": "msedge",
        "label": "Microsoft Edge",
        "match": ("msedge.exe", "msedge"),
        "why": (
            "Same idea as Chrome: each tab/extension is a process holding page memory."
        ),
        "close_when": "Close unused tabs or quit Edge if you are not browsing.",
        "safe_to_close": "yes",
        "priority": 88,
    },
    {
        "id": "ollama",
        "label": "Ollama (local AI)",
        "match": ("llama-server.exe", "llama-server", "ollama.exe", "ollama"),
        "why": (
            "Ollama loads language-model weights into RAM (often 1–8+ GB) so answers "
            "are fast. The model stays resident even when you are idle."
        ),
        "close_when": (
            "Quit Ollama when you are not using a local model. "
            "This is usually one of the best single free-RAM actions on a memory-limited laptop."
        ),
        "safe_to_close": "yes",
        "priority": 95,
    },
    {
        "id": "chatgpt",
        "label": "ChatGPT desktop",
        "match": ("chatgpt.exe", "chatgpt"),
        "why": (
            "Desktop ChatGPT is an Electron-style app with multiple helper processes "
            "for the UI and background sync."
        ),
        "close_when": "Close it if you can use ChatGPT in the browser instead, or are not chatting.",
        "safe_to_close": "yes",
        "priority": 85,
    },
    {
        "id": "code",
        "label": "VS Code",
        "match": ("code.exe", "code"),
        "why": (
            "Same family as Cursor: editor + extensions + language servers keep "
            "project state in memory."
        ),
        "close_when": "Close VS Code if you are already in Cursor (running both doubles the cost).",
        "safe_to_close": "yes",
        "priority": 84,
    },
    {
        "id": "obsidian",
        "label": "Obsidian",
        "match": ("obsidian.exe", "obsidian"),
        "why": "Notes app keeps your vault index and open panes in memory for instant search.",
        "close_when": "Close if you are not taking notes right now.",
        "safe_to_close": "yes",
        "priority": 70,
    },
    {
        "id": "steam",
        "label": "Steam",
        "match": ("steam.exe", "steamwebhelper.exe", "steamwebhelper", "steam"),
        "why": "Steam keeps the store UI and overlay helpers warm in the background.",
        "close_when": "Quit Steam when you are not gaming or downloading.",
        "safe_to_close": "yes",
        "priority": 75,
    },
    {
        "id": "discord",
        "label": "Discord",
        "match": ("discord.exe", "discord"),
        "why": "Discord stays connected for notifications and caches recent chat/media.",
        "close_when": "Quit if you do not need notifications while working.",
        "safe_to_close": "yes",
        "priority": 72,
    },
    {
        "id": "spotify",
        "label": "Spotify",
        "match": ("spotify.exe", "spotify"),
        "why": "Caches audio and UI assets so playback starts quickly.",
        "close_when": "Close if you are not listening.",
        "safe_to_close": "yes",
        "priority": 65,
    },
    {
        "id": "teams",
        "label": "Microsoft Teams",
        "match": ("ms-teams.exe", "teams.exe", "teams"),
        "why": "Keeps chat/meeting state ready; Electron-style footprint is often large.",
        "close_when": "Quit when you have no meetings and can check chat later on the web.",
        "safe_to_close": "yes",
        "priority": 80,
    },
    {
        "id": "slack",
        "label": "Slack",
        "match": ("slack.exe", "slack"),
        "why": "Keeps workspaces and unread state in memory for instant switching.",
        "close_when": "Close unused workspaces or quit Slack during deep focus.",
        "safe_to_close": "yes",
        "priority": 78,
    },
    {
        "id": "explorer",
        "label": "Windows Explorer",
        "match": ("explorer.exe",),
        "why": "Core Windows shell (taskbar, desktop, file windows). Normal to see always.",
        "close_when": "Do not quit this to free RAM — Windows will restart it; little lasting gain.",
        "safe_to_close": "no",
        "priority": 10,
    },
    {
        "id": "defender",
        "label": "Windows Security (Defender)",
        "match": ("msmpeng.exe", "securityhealthservice.exe"),
        "why": "Antivirus scanning and real-time protection hold definitions and scan buffers.",
        "close_when": "Do not disable this for RAM. Temporary spikes during scans are normal.",
        "safe_to_close": "no",
        "priority": 5,
    },
    {
        "id": "memory_compression",
        "label": "Memory Compression",
        "match": ("memory compression", "memcompression"),
        "why": (
            "Windows compresses unused pages in RAM so more apps fit before paging to disk. "
            "High usage here means the system is already under memory pressure."
        ),
        "close_when": "You cannot close this. Free RAM by closing heavy apps instead.",
        "safe_to_close": "no",
        "priority": 8,
    },
    {
        "id": "svchost",
        "label": "Windows service host (svchost)",
        "match": ("svchost.exe",),
        "why": "Many Windows services share svchost processes. Normal system overhead.",
        "close_when": "Do not kill svchost. Closing user apps is safer and more effective.",
        "safe_to_close": "no",
        "priority": 4,
    },
    {
        "id": "brother",
        "label": "Brother printer helper",
        "match": ("ipsmonitor.exe", "brwinsck.exe", "controlcenter"),
        "why": "Printer utilities watch for jobs and device status in the background.",
        "close_when": "Exit from the tray if you are not printing (optional).",
        "safe_to_close": "partial",
        "priority": 40,
    },
    {
        "id": "snippingtool",
        "label": "Snipping Tool",
        "match": ("snippingtool.exe",),
        "why": "Windows screenshot / screen-capture app. Can stay open after a capture.",
        "close_when": "Close it if you are done taking screenshots.",
        "safe_to_close": "yes",
        "priority": 55,
    },
    {
        "id": "searchindexer",
        "label": "Windows Search Indexer",
        "match": ("searchindexer.exe",),
        "why": "Builds the Windows search index so Start/File Explorer find files quickly.",
        "close_when": "Do not kill this for RAM; spikes during indexing are normal.",
        "safe_to_close": "no",
        "priority": 6,
    },
    {
        "id": "dwm",
        "label": "Desktop Window Manager",
        "match": ("dwm.exe",),
        "why": "Composites the Windows desktop (window animations, transparency, multi-monitor).",
        "close_when": "Leave it alone — required for a normal desktop display.",
        "safe_to_close": "no",
        "priority": 3,
    },
    {
        "id": "system_idle",
        "label": "System Idle Process",
        "match": ("system idle process",),
        "why": "Not a real app — shows unused CPU time. High % here means the PC is mostly idle.",
        "close_when": "Cannot be closed; high idle CPU is a good sign.",
        "safe_to_close": "no",
        "priority": 1,
    },
    {
        "id": "system",
        "label": "Windows System kernel",
        "match": ("system",),
        "why": "Core Windows kernel/worker threads. Normal always-on system overhead.",
        "close_when": "Do not kill System.",
        "safe_to_close": "no",
        "priority": 2,
    },
    {
        "id": "sqlserver",
        "label": "SQL Server",
        "match": ("sqlservr.exe",),
        "why": "Database engine holding caches and query memory for local SQL Server instances.",
        "close_when": "Stop the SQL Server service only if you are not using local databases.",
        "safe_to_close": "partial",
        "priority": 60,
    },
    {
        "id": "python",
        "label": "Python",
        "match": ("python.exe", "python3.exe", "python3.11.exe", "python3.12.exe", "pythonw.exe"),
        "why": "Python runtime for scripts, notebooks, Streamlit, or other tools you launched.",
        "close_when": "Stop the script/app if you no longer need it (this dashboard itself may use Python).",
        "safe_to_close": "partial",
        "priority": 50,
    },
]

_SAFE_LABEL = {
    "yes": "Yes — safe to quit if you do not need it",
    "partial": "Partially — close extras, keep what you are using",
    "no": "No — leave it alone",
}


def _match_guide(process_name: str) -> dict[str, Any] | None:
    name = (process_name or "").lower()
    # Prefer exact token matches so short tokens like "system" do not steal
    # longer names (e.g. "System Idle Process").
    for guide in APP_GUIDE:
        for token in guide["match"]:
            if name == token:
                return guide
    for guide in APP_GUIDE:
        for token in guide["match"]:
            if name.startswith(token):
                return guide
    return None


def describe_process(process_name: str) -> dict[str, str]:
    """Return friendly real name + function description for a process executable."""
    name = process_name or "?"
    guide = _match_guide(name)
    if guide:
        return {
            "real_name": guide["label"],
            "description": guide["why"],
        }
    return {
        "real_name": name,
        "description": (
            "No built-in profile yet. Often a background helper, runtime, "
            "or app you installed — close only if you recognize it."
        ),
    }


def enrich_process_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Add real_name and description columns next to name for dashboard tables."""
    enriched: list[dict[str, Any]] = []
    for row in rows:
        info = describe_process(str(row.get("name") or "?"))
        out = dict(row)
        # Insert friendly columns immediately after name when present.
        ordered: dict[str, Any] = {}
        for key, value in out.items():
            ordered[key] = value
            if key == "name":
                ordered["real_name"] = info["real_name"]
                ordered["description"] = info["description"]
        if "name" not in ordered:
            ordered["real_name"] = info["real_name"]
            ordered["description"] = info["description"]
        enriched.append(ordered)
    return enriched


def explain_apps(apps: list[dict[str, Any]], limit: int = 12) -> list[dict[str, Any]]:
    """
    Enrich grouped app footprints with why/close advice.

    `apps` items: name, count, mem_mb, cpu_percent (from metrics.collect).
    """
    rows: list[dict[str, Any]] = []
    for app in apps[: max(limit * 2, limit)]:
        name = app.get("name") or "?"
        guide = _match_guide(name)
        if guide:
            can_kill = guide["safe_to_close"] in {"yes", "partial"}
            rows.append(
                {
                    "app": guide["label"],
                    "process": name,
                    "mem_mb": app.get("mem_mb", 0),
                    "count": app.get("count", 0),
                    "why": guide["why"],
                    "close_when": guide["close_when"],
                    "safe_to_close": _SAFE_LABEL[guide["safe_to_close"]],
                    "safe_code": guide["safe_to_close"],
                    "priority": guide["priority"],
                    "known": True,
                    "guide_id": guide["id"],
                    "match": tuple(guide["match"]),
                    "can_kill": can_kill,
                }
            )
        else:
            mem = float(app.get("mem_mb") or 0)
            if mem < 80:
                continue
            rows.append(
                {
                    "app": name,
                    "process": name,
                    "mem_mb": mem,
                    "count": app.get("count", 0),
                    "why": (
                        "No built-in profile for this process. Large working sets usually mean "
                        "caches, open documents, a runtime (Python/Node/Java), or a background helper."
                    ),
                    "close_when": (
                        "Close it only if you recognize the app and are not using it. "
                        "If unsure, leave it — killing unknown system processes can break things."
                    ),
                    "safe_to_close": "Only if you know the app",
                    "safe_code": "partial",
                    "priority": 20,
                    "known": False,
                    "guide_id": None,
                    "match": (name.lower(),),
                    "can_kill": False,
                }
            )

    # Prefer high memory, then known high-priority guides
    rows.sort(key=lambda r: (r["mem_mb"], r["priority"]), reverse=True)
    return rows[:limit]


def summary_advice(ram_percent: float, explained: list[dict[str, Any]]) -> list[str]:
    tips: list[str] = []
    if ram_percent >= 85:
        tips.append(
            f"RAM is at {ram_percent}% — your PC will feel slow because Windows may page to disk."
        )
    elif ram_percent >= 75:
        tips.append(f"RAM is at {ram_percent}% — a bit tight; closing 1–2 heavy apps will help.")
    else:
        tips.append(f"RAM is at {ram_percent}% — comfortable for now.")

    closable = [r for r in explained if r["safe_code"] == "yes" and r["mem_mb"] >= 200]
    if closable:
        top = closable[0]
        tips.append(
            f"Best candidate to free memory: **{top['app']}** (~{top['mem_mb']:.0f} MB) — {top['close_when']}"
        )
    partial = [r for r in explained if r["safe_code"] == "partial" and r["mem_mb"] >= 500]
    if partial:
        tips.append(
            f"Trim extras in **{partial[0]['app']}** (~{partial[0]['mem_mb']:.0f} MB) before quitting unrelated apps."
        )
    return tips


# Quitting these from the dashboard would usually kill the dashboard itself.
_DASHBOARD_BLOCKLIST = {"cursor", "python"}


def suggest_quittable(
    apps: list[dict[str, Any]],
    *,
    min_mb: float = 80.0,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """
    Rank currently running, known-safe-to-quit apps by memory use.

    Based on live app footprints — not a fixed dropdown order.
    """
    explained = explain_apps(apps, limit=max(limit * 3, 20))
    rows = [
        r
        for r in explained
        if r.get("can_kill")
        and r.get("guide_id") not in _DASHBOARD_BLOCKLIST
        and float(r.get("mem_mb") or 0) >= min_mb
    ]
    rows.sort(key=lambda r: float(r["mem_mb"]), reverse=True)
    return rows[:limit]
