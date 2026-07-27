"""Plain-English explanations for quit/kill failures shown in the UI."""

from __future__ import annotations

from typing import Any


def explain_quit_failures(failed: list[dict[str, Any]]) -> str:
    """
    Turn raw quit failures into a short plain-English explanation for the UI.
    """
    if not failed:
        return ""

    errors = " ".join(str(row.get("error", "")).lower() for row in failed)
    names = sorted({str(row.get("name") or "?") for row in failed})
    name_list = ", ".join(f"`{n}`" for n in names)
    count = len(failed)

    if "pid not found" in errors or "no such process" in errors:
        return (
            f"**What this means:** {count} listed process(es) ({name_list}) were already "
            "gone by the time the stop command ran. That is common when an app uses "
            "many helper processes — closing the main one often removes the rest "
            "automatically. Usually nothing is left to fix; hit **Refresh now** to "
            "confirm RAM dropped."
        )

    if "access is denied" in errors or "access denied" in errors:
        return (
            f"**What this means:** Windows blocked stopping {count} process(es) "
            f"({name_list}). They may need admin rights, or they are protected "
            "system processes. Try closing the app from its own Quit/Exit menu, "
            "or run this dashboard as administrator only if you trust the app."
        )

    return (
        f"**What this means:** {count} process(es) ({name_list}) could not be stopped. "
        "They may have exited on their own, or Windows refused the request. "
        "Hit **Refresh now** to see what is still running."
    )
