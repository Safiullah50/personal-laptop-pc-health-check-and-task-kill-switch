"""Page 2 — explain what is using RAM and whether to close it."""

from __future__ import annotations

import time

import pandas as pd
import streamlit as st

from health.actions import quit_matching
from health.metrics import collect
from health.quit_explain import explain_quit_failures
from health.ram_guide import explain_apps, summary_advice

DEFAULT_REFRESH_MINUTES = 5
REFRESH_MINUTE_OPTIONS = list(range(1, 31))


def _sidebar_refresh_minutes() -> int:
    st.sidebar.header("Auto-refresh")
    minutes = int(
        st.sidebar.selectbox(
            "Refresh every",
            options=REFRESH_MINUTE_OPTIONS,
            index=REFRESH_MINUTE_OPTIONS.index(DEFAULT_REFRESH_MINUTES),
            format_func=lambda m: f"{m} min" if m != 1 else "1 min",
            help="How often the RAM rankings reload.",
            key="ram_refresh_every",
        )
    )
    if st.sidebar.button(
        "Refresh now",
        use_container_width=True,
        key="ram_sidebar_refresh_now",
        help="Reload RAM rankings immediately (useful after closing an app).",
    ):
        st.rerun()
    return minutes


def _render_kill_result() -> None:
    result = st.session_state.pop("ram_kill_result", None)
    if not result:
        return
    if result.get("killed"):
        st.success(result["message"])
    else:
        st.info(result.get("message", "Nothing changed."))
    failed = result.get("failed") or []
    if failed:
        st.warning(explain_quit_failures(failed))
        with st.expander("Technical details", expanded=False):
            st.caption(
                "Raw stop results for troubleshooting — usually safe to ignore "
                "when the message above says processes were already gone."
            )
            st.dataframe(
                [
                    {
                        "PID": row.get("pid"),
                        "Name": row.get("name"),
                        "MB": row.get("mem_mb"),
                        "Error": row.get("error"),
                    }
                    for row in failed
                ],
                use_container_width=True,
                hide_index=True,
            )


def _render_live() -> None:
    snap = collect()
    ram = snap["ram"]
    explained = explain_apps(snap["apps"], limit=12)
    tips = summary_advice(float(ram["percent"]), explained)

    st.subheader("Snapshot")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("RAM used", f"{ram['percent']}%")
    c2.metric("Used", f"{ram['used_gb']} GB")
    c3.metric("Available", f"{ram['available_gb']} GB")
    c4.metric("Total", f"{ram['total_gb']} GB")

    st.subheader("What to do")
    for tip in tips:
        if ram["percent"] >= 85:
            st.warning(tip)
        else:
            st.info(tip)

    st.subheader("Biggest RAM users")
    st.caption(
        "Grouped by process name. Use Kill only for apps you recognize and do not need."
    )

    for row in explained:
        # Unique per process name so ollama.exe / llama-server.exe don't clash
        key = f"{row.get('guide_id') or 'app'}_{row['process']}"
        with st.expander(
            f"{row['app']}  ·  {row['mem_mb']:.0f} MB  ·  {row['count']} process(es)",
            expanded=row is explained[0],
        ):
            st.markdown(f"**Process name:** `{row['process']}`")
            st.markdown(f"**Why it uses RAM:** {row['why']}")
            st.markdown(f"**Why / when to close it:** {row['close_when']}")
            st.markdown(f"**Safe to close?** {row['safe_to_close']}")

            if not row.get("can_kill"):
                st.caption("No kill button — this is a system / protected process.")
                continue

            if row.get("guide_id") == "cursor":
                st.warning(
                    "Killing Cursor will close this editor and stop the dashboard. "
                    "Only do this if you meant to quit Cursor entirely."
                )

            confirm = st.checkbox(
                f"I confirm I want to kill **{row['app']}** (~{row['mem_mb']:.0f} MB)",
                key=f"confirm_kill_{key}",
            )
            if st.button(
                f"Kill {row['app']}",
                type="primary",
                disabled=not confirm,
                key=f"kill_btn_{key}",
            ):
                st.session_state["ram_kill_result"] = quit_matching(
                    row["match"],
                    label=row["app"],
                )
                st.rerun()

    st.subheader("Quick table")
    table = pd.DataFrame(
        [
            {
                "App": r["app"],
                "MB": r["mem_mb"],
                "Processes": r["count"],
                "Safe to close?": r["safe_to_close"],
                "Can kill here?": "Yes" if r.get("can_kill") else "No",
                "When to close": r["close_when"],
            }
            for r in explained
        ]
    )
    st.dataframe(table, use_container_width=True, hide_index=True)


def main() -> None:
    refresh_minutes = _sidebar_refresh_minutes()
    refresh_seconds = refresh_minutes * 60

    st.title("What is using RAM — and should you close it?")
    st.caption(
        f"{time.strftime('%Y-%m-%d %H:%M:%S')} · "
        f"auto-refresh every {refresh_minutes} min · "
        "Kill only when you confirm — system apps stay locked."
    )

    _render_kill_result()

    @st.fragment(run_every=refresh_seconds)
    def live() -> None:
        _render_live()

    live()

    st.divider()
    st.caption(
        "Kill stops matching processes for that app. Defender, Explorer, svchost, and "
        "Memory Compression cannot be killed from this page."
    )


main()
