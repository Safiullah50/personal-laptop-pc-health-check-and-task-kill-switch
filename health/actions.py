"""Safe quit helpers — whitelist only, never arbitrary PID kill from free text."""

from __future__ import annotations

from typing import Any

import psutil

# Process name stems (case-insensitive). Matched against process name without path.
WHITELIST: dict[str, dict[str, Any]] = {
    "ollama": {
        "label": "Ollama (local LLM)",
        "names": {"ollama.exe", "ollama", "llama-server.exe", "llama-server"},
        "enabled_by_default": True,
    },
    "chatgpt": {
        "label": "ChatGPT desktop",
        "names": {"chatgpt.exe", "chatgpt"},
        "enabled_by_default": False,
    },
    "steam": {
        "label": "Steam web helper",
        "names": {"steamwebhelper.exe", "steamwebhelper"},
        "enabled_by_default": False,
    },
}


def list_whitelist_keys() -> list[str]:
    return list(WHITELIST.keys())


def list_whitelist_matches(app_key: str) -> list[dict[str, Any]]:
    """List running processes that match a whitelist key (read-only)."""
    key = app_key.lower().strip()
    if key not in WHITELIST:
        raise ValueError(f"Unknown app key '{app_key}'. Allowed: {list(WHITELIST)}")

    names = {n.lower() for n in WHITELIST[key]["names"]}
    matches: list[dict[str, Any]] = []
    for proc in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            pname = (proc.info.get("name") or "").lower()
            if pname not in names:
                continue
            mem = proc.info.get("memory_info")
            rss = mem.rss if mem else 0
            matches.append(
                {
                    "pid": proc.info["pid"],
                    "name": proc.info.get("name"),
                    "mem_mb": round(rss / (1024**2), 1),
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return matches


def quit_app(app_key: str, timeout_seconds: float = 3.0) -> dict[str, Any]:
    """
    Terminate whitelist-matched processes.

    Tries graceful terminate() first, then kill() if still alive.
    """
    key = app_key.lower().strip()
    if key not in WHITELIST:
        raise ValueError(f"Unknown app key '{app_key}'. Allowed: {list(WHITELIST)}")

    before = list_whitelist_matches(key)
    if not before:
        return {
            "app": key,
            "label": WHITELIST[key]["label"],
            "killed": [],
            "failed": [],
            "freed_mb_estimate": 0.0,
            "message": "No matching processes were running.",
        }

    killed: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    freed = 0.0

    for row in before:
        pid = row["pid"]
        try:
            proc = psutil.Process(pid)
            proc.terminate()
            try:
                proc.wait(timeout=timeout_seconds)
            except psutil.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=timeout_seconds)
            killed.append(row)
            freed += float(row["mem_mb"])
        except (psutil.NoSuchProcess, psutil.AccessDenied) as exc:
            failed.append({**row, "error": str(exc)})

    return {
        "app": key,
        "label": WHITELIST[key]["label"],
        "killed": killed,
        "failed": failed,
        "freed_mb_estimate": round(freed, 1),
        "message": (
            f"Stopped {len(killed)} process(es); "
            f"~{round(freed, 1)} MB estimated freed."
            if killed
            else "Nothing was stopped."
        ),
    }


def _name_matches(process_name: str, match_tokens: tuple[str, ...] | list[str]) -> bool:
    name = (process_name or "").lower()
    for token in match_tokens:
        t = token.lower()
        if name == t or name.startswith(t):
            return True
    return False


def list_matching_processes(match_tokens: tuple[str, ...] | list[str]) -> list[dict[str, Any]]:
    """List running processes whose names match any token (read-only)."""
    matches: list[dict[str, Any]] = []
    for proc in psutil.process_iter(["pid", "name", "memory_info"]):
        try:
            pname = proc.info.get("name") or ""
            if not _name_matches(pname, match_tokens):
                continue
            mem = proc.info.get("memory_info")
            rss = mem.rss if mem else 0
            matches.append(
                {
                    "pid": proc.info["pid"],
                    "name": pname,
                    "mem_mb": round(rss / (1024**2), 1),
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    return matches


def quit_matching(
    match_tokens: tuple[str, ...] | list[str],
    label: str,
    timeout_seconds: float = 3.0,
) -> dict[str, Any]:
    """
    Terminate processes matching known tokens (used by the RAM guide kill buttons).

    Prefer whitelist quit_app() when an app_key exists; this is for guide-driven kills.
    """
    tokens = tuple(match_tokens)
    if not tokens:
        raise ValueError("match_tokens must not be empty")

    before = list_matching_processes(tokens)
    if not before:
        return {
            "app": label,
            "label": label,
            "killed": [],
            "failed": [],
            "freed_mb_estimate": 0.0,
            "message": f"No matching processes were running for {label}.",
        }

    killed: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    freed = 0.0

    for row in before:
        pid = row["pid"]
        try:
            proc = psutil.Process(pid)
            proc.terminate()
            try:
                proc.wait(timeout=timeout_seconds)
            except psutil.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=timeout_seconds)
            killed.append(row)
            freed += float(row["mem_mb"])
        except (psutil.NoSuchProcess, psutil.AccessDenied) as exc:
            failed.append({**row, "error": str(exc)})

    return {
        "app": label,
        "label": label,
        "killed": killed,
        "failed": failed,
        "freed_mb_estimate": round(freed, 1),
        "message": (
            f"Stopped {len(killed)} {label} process(es); "
            f"~{round(freed, 1)} MB estimated freed."
            if killed
            else f"Nothing was stopped for {label}."
        ),
    }
