# Build history — changes, mistakes, fixes

How v1 evolved, including mistakes so they are not repeated. Paths and machine-specific details are kept generic on purpose.

## Timeline

1. Live laptop health check → RAM (not CPU) was the main pain on a memory-constrained machine.
2. Chose **local Streamlit** + **learning Jupyter notebook**.
3. Built shared `health/` package: metrics, SQLite history, alerts, safe quit.
4. Added multipage UI: live dashboard + **What is using RAM**.
5. Iterated on refresh, kill UX, explanations, live suggestions, desktop launcher.

## Feature changes (what shipped)

| Change | Why |
|--------|-----|
| Auto-refresh **5 min** default, sidebar **1–30 min** | 2s refresh was too aggressive |
| **Refresh now** under Auto-refresh | Update immediately after quitting an app |
| Page 2: RAM why / when / safe-to-close + **Kill** | Understand memory, not only numbers |
| Same Auto-refresh + `st.fragment` on **both** pages | Page 2 should not feel different from page 1 |
| `real_name` + `description` next to process `name` | Exe names like `MsMpEng.exe` are opaque |
| Plain-English kill failure text | Raw `PID not found` dumps were scary but usually harmless |
| Page 1 quit = **live suggestions** by RAM | Fixed “favorite app first” whitelist was misleading |
| `start-dashboard.ps1` / `.bat` + Desktop shortcut | One-click launch without typing commands |
| `health/quit_explain.py` | Isolate quit messages; avoid stale `actions` imports |

## Mistakes & fixes

| Mistake | Symptom | Cause | Fix |
|---------|---------|-------|-----|
| `REFRESH_SECONDS = 2` | Constant reload noise | Too eager “live” default | 5 min default + 1–30 dropdown |
| Page 2 only manual refresh | Felt wrong / “too quick” vs page 1 | Incomplete parity | Match page 1 fragment + sidebar |
| Assumed IP was changing | Panic about `127.0.0.1` / page path | Confused page route with host | Host is always localhost; path is page id |
| `ImportError` after editing shared modules | Red crash in browser | Stale Streamlit process / module | Full restart; clear `__pycache__`; free port 8501 |
| CORS warning on startup | Scary yellow terminal block | Bad config combo | Removed incompatible `enableCORS=false` |
| Fixed whitelist quit UI | Showed a default app “not running” while browsers were heavy | Static option list | Rank running killable apps by MB |
| Dumping raw `failed=[...]` | Unreadable errors after Kill | No UX for multi-process apps | Explain PID-not-found as “already gone” |
| Second page not visible | Sidebar looked single-page | Needed restart / nav wiring | `st.navigation` in `app.py` + restart |
| Incomplete Memory Compression match | Mis-labeled process | Missing token | Match `memcompression` too |
| Install full `jupyter` on Windows | Install failure | Long paths / metapackage | `ipykernel` only |
| Used `$pid` in PowerShell | Wrong process semantics | `$pid` is reserved | Use `$procId` |
| Expected browser auto-open with `headless=true` | Server up, no browser | Streamlit headless skips browser | Launcher opens URL when 8501 is ready |

## Operating rules (keep)

1. Start via Desktop shortcut or `start-dashboard.ps1` (project folder + project `.venv`).
2. After editing `health/`, **restart** Streamlit — do not rely on hot-reload alone.
3. Only one listener on port **8501**.
4. Never kill free-text PIDs; only guide/whitelist-gated names.
5. Do not suggest quitting Cursor/Python from page 1’s quit panel.
