"""Page 1 — live PC health dashboard."""

from __future__ import annotations

import time

import pandas as pd
import plotly.express as px
import streamlit as st

from health.actions import quit_matching
from health.alerts import DEFAULT_THRESHOLDS, evaluate_alerts
from health.history import HistoryStore
from health.metrics import collect
from health.quit_explain import explain_quit_failures
from health.ram_guide import enrich_process_rows, suggest_quittable

DEFAULT_REFRESH_MINUTES = 5
REFRESH_MINUTE_OPTIONS = list(range(1, 31))


@st.cache_resource
def get_store() -> HistoryStore:
    return HistoryStore()


def _sidebar_refresh_minutes() -> int:
    st.sidebar.header("Auto-refresh")
    minutes = int(
        st.sidebar.selectbox(
            "Refresh every",
            options=REFRESH_MINUTE_OPTIONS,
            index=REFRESH_MINUTE_OPTIONS.index(DEFAULT_REFRESH_MINUTES),
            format_func=lambda m: f"{m} min" if m != 1 else "1 min",
            help="How often the live metrics block reloads and saves a history sample.",
        )
    )
    if st.sidebar.button(
        "Refresh now",
        use_container_width=True,
        key="sidebar_refresh_now",
        help="Reload metrics and the quit list immediately (useful after closing an app).",
    ):
        st.rerun()
    return minutes


def _sidebar_thresholds() -> dict[str, float]:
    st.sidebar.header("Alert thresholds")
    ram = st.sidebar.slider("RAM %", 50, 99, int(DEFAULT_THRESHOLDS["ram_percent"]))
    commit = st.sidebar.slider(
        "Commit %", 50, 99, int(DEFAULT_THRESHOLDS["commit_percent"])
    )
    cpu = st.sidebar.slider("CPU %", 50, 99, int(DEFAULT_THRESHOLDS["cpu_percent"]))
    st.sidebar.caption("Local only — data never leaves this laptop.")
    return {
        "ram_percent": float(ram),
        "commit_percent": float(commit),
        "cpu_percent": float(cpu),
    }


def _sidebar_history_window() -> int:
    st.sidebar.header("History window")
    label = st.sidebar.radio(
        "Show last",
        options=["15 minutes", "1 hour", "Session (24h)"],
        index=0,
    )
    return {"15 minutes": 15, "1 hour": 60, "Session (24h)": 24 * 60}[label]


def _render_alerts(alerts: list[dict]) -> None:
    if not alerts:
        st.success("No alerts — thresholds look OK.")
        return
    for a in alerts:
        if a["level"] == "critical":
            st.error(a["message"])
        else:
            st.warning(a["message"])


def _render_metrics(snap: dict) -> None:
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("CPU", f"{snap['cpu']['percent']}%")
    c2.metric(
        "RAM",
        f"{snap['ram']['percent']}%",
        f"{snap['ram']['available_gb']} GB free",
    )
    c3.metric(
        "Commit",
        f"{snap['commit']['percent']}%",
        f"{snap['commit']['free_gb']} GB free",
    )
    c4.metric("Disk", f"{snap['disk_percent']}%")
    bat = snap["battery"]
    bat_label = f"{bat['percent']}%" if bat["percent"] is not None else "N/A"
    c5.metric("Battery", bat_label, bat.get("status_text"))
    c6.metric("Uptime", f"{snap['uptime']['uptime_hours']} h")


def _render_charts(store: HistoryStore, minutes: int) -> None:
    df = store.since_minutes(minutes)
    if df.empty or len(df) < 2:
        st.info("Collecting samples… charts appear after a few refresh cycles.")
        return
    df = df.copy()
    df["ts"] = pd.to_datetime(df["ts"], utc=True, errors="coerce")
    long = df.melt(
        id_vars=["ts"],
        value_vars=["cpu", "ram_pct", "commit_pct", "disk_pct"],
        var_name="metric",
        value_name="percent",
    )
    rename = {
        "cpu": "CPU %",
        "ram_pct": "RAM %",
        "commit_pct": "Commit %",
        "disk_pct": "Disk %",
    }
    long["metric"] = long["metric"].map(rename)
    fig = px.line(
        long,
        x="ts",
        y="percent",
        color="metric",
        title="Resource history",
        labels={"ts": "Time", "percent": "%"},
    )
    fig.update_layout(legend_title_text="", margin=dict(l=10, r=10, t=40, b=10), height=360)
    st.plotly_chart(fig, use_container_width=True)


def _process_table(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(enrich_process_rows(rows))
    preferred = [
        "pid",
        "name",
        "real_name",
        "description",
        "cpu_percent",
        "mem_mb",
        "count",
    ]
    cols = [c for c in preferred if c in df.columns] + [
        c for c in df.columns if c not in preferred
    ]
    return df[cols]


def _render_tables(snap: dict) -> None:
    left, right = st.columns(2)
    with left:
        st.subheader("Top by memory")
        st.dataframe(
            _process_table(snap["top_by_memory"]),
            use_container_width=True,
            hide_index=True,
        )
        st.subheader("App footprints")
        st.dataframe(
            _process_table(snap["apps"]),
            use_container_width=True,
            hide_index=True,
        )
    with right:
        st.subheader("Top by CPU (instant)")
        st.dataframe(
            _process_table(snap["top_by_cpu"]),
            use_container_width=True,
            hide_index=True,
        )
        st.subheader("Disks")
        st.dataframe(pd.DataFrame(snap["disks"]), use_container_width=True, hide_index=True)


def _render_quit_panel() -> None:
    st.subheader("Quit heavy apps (suggested from live RAM)")
    st.caption(
        "Suggestions are ranked from what is running **right now**. "
        "Only known apps can be stopped — system processes stay locked. Confirm before quitting."
    )

    snap = collect()
    ram_pct = float(snap["ram"]["percent"])
    suggestions = suggest_quittable(snap["apps"])

    if not suggestions:
        st.info(
            f"RAM is at {ram_pct}% — no known quittable heavy apps are running right now. "
            "Open **What is using RAM** for a fuller breakdown."
        )
        result = st.session_state.pop("quit_result", None)
        if result:
            _render_quit_result(result)
        return

    top = suggestions[0]
    st.success(
        f"**Suggested now:** {top['app']} (~{top['mem_mb']:.0f} MB, "
        f"{top['count']} process(es)) — RAM at {ram_pct}%. {top['close_when']}"
    )

    labels = {
        i: (
            f"{row['app']} · {row['mem_mb']:.0f} MB · "
            f"{row['count']} process(es) · {row['safe_to_close']}"
        )
        for i, row in enumerate(suggestions)
    }
    choice = st.selectbox(
        "Running apps you can quit (heaviest first)",
        options=list(labels.keys()),
        index=0,
        format_func=lambda i: labels[i],
    )
    selected = suggestions[int(choice)]

    st.write(
        f"Selected: **{selected['app']}** (`{selected['process']}`) · "
        f"~{selected['mem_mb']:.0f} MB · {selected['count']} process(es)"
    )
    st.caption(selected["why"])

    confirm = st.checkbox(
        f"I confirm I want to quit **{selected['app']}** "
        f"(~{selected['mem_mb']:.0f} MB)",
        key="confirm_quit_suggested",
    )
    if st.button(
        "Quit selected app",
        type="primary",
        disabled=not confirm,
        key="quit_selected_app",
    ):
        st.session_state["quit_result"] = quit_matching(
            selected["match"],
            label=selected["app"],
        )
        st.rerun()

    result = st.session_state.pop("quit_result", None)
    if result:
        _render_quit_result(result)


def _render_quit_result(result: dict) -> None:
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


def main() -> None:
    refresh_minutes = _sidebar_refresh_minutes()
    refresh_seconds = refresh_minutes * 60

    st.title("PC Health Check")
    st.caption(
        f"{time.strftime('%Y-%m-%d %H:%M:%S')} · Local dashboard · "
        f"auto-refresh every {refresh_minutes} min · "
        "Open **What is using RAM** from the sidebar page list."
    )

    thresholds = _sidebar_thresholds()
    minutes = _sidebar_history_window()
    store = get_store()

    @st.fragment(run_every=refresh_seconds)
    def live() -> None:
        snap = collect()
        store.append_snapshot(snap)
        store.prune_older_than_hours(24)

        alerts = evaluate_alerts(snap, thresholds)
        _render_alerts(alerts)

        st.markdown(
            f"**Host:** {snap['hostname']} · **OS:** {snap['os']} · "
            f"**Boot:** {snap['uptime']['boot_time']}"
        )
        _render_metrics(snap)
        _render_charts(store, minutes)
        _render_tables(snap)

    live()
    st.divider()
    _render_quit_panel()


main()
