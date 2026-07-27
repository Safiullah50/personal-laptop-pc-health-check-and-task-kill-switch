"""Local PC health monitoring helpers shared by Streamlit and the learning notebook."""

from health.metrics import collect
from health.alerts import DEFAULT_THRESHOLDS, evaluate_alerts
from health.history import HistoryStore
from health.actions import list_whitelist_matches, quit_app
from health.ram_guide import explain_apps, summary_advice

__all__ = [
    "collect",
    "DEFAULT_THRESHOLDS",
    "evaluate_alerts",
    "HistoryStore",
    "list_whitelist_matches",
    "quit_app",
    "explain_apps",
    "summary_advice",
]
