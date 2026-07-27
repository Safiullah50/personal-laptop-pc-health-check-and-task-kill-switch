# Personal Laptop / PC Health Check and Task Kill Switch

Local-only laptop monitor for Windows: live CPU/RAM/disk/battery, history charts, alerts, and a **safe kill switch** for heavy apps you choose to close.

Nothing leaves your machine. Streamlit binds to `127.0.0.1` only.

## Features

- Live metrics: CPU, RAM, commit charge, disk, battery, uptime
- History charts (local SQLite)
- Alert thresholds you can tune in the sidebar
- **What is using RAM** page — plain-English why apps use memory and when to close them
- Confirm-before-kill for known apps (system processes stay protected)
- Page 1 quit list ranks apps from **what is running now**
- Auto-refresh every 1–30 minutes (default 5), plus **Refresh now**
- Process tables with friendly **real name** and **description**
- Optional Desktop shortcut launcher (Windows)

## Requirements

- Windows (psutil + optional WMI for commit charge)
- Python 3.10+ recommended
- A virtual environment

## Setup

```powershell
cd path\to\personal-laptop-pc-health-check-and-task-kill-switch
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

### Desktop icon (Windows)

```powershell
powershell -ExecutionPolicy Bypass -File .\install-desktop-shortcut.ps1
```

Then double-click **PC Health Check** on your Desktop.

- Console stays open — press **Ctrl+C** to quit
- Browser opens [http://127.0.0.1:8501](http://127.0.0.1:8501) when ready

### Terminal

```powershell
.\start-dashboard.ps1
```

Or:

```powershell
.\.venv\Scripts\Activate.ps1
streamlit run app.py --server.address 127.0.0.1
```

### Pages

| Page | Purpose |
|------|---------|
| **PC Health Check** | Live metrics, history, alerts, live quit suggestions |
| **What is using RAM** | Why apps use RAM, when to close, confirm + Kill |

## Learn with the notebook

Open `learn_pc_health.ipynb` and run cells with **Shift+Enter**.

Select the project `.venv` kernel if prompted.

## Project layout

| Path | Purpose |
|------|---------|
| `app.py` | Streamlit entry + sidebar page navigation |
| `views/dashboard.py` | Live metrics, alerts, suggested quit |
| `views/ram_guide_page.py` | RAM explanations + Kill |
| `learn_pc_health.ipynb` | Block-by-block learning notebook |
| `health/` | Shared metrics, history, alerts, actions, RAM guide |
| `start-dashboard.ps1` / `.bat` | Launcher (venv + free port 8501 + open browser) |
| `install-desktop-shortcut.ps1` | Creates a Desktop shortcut |
| `docs/build-history.md` | Design notes, mistakes, and fixes from v1 |
| `data/` | Local SQLite samples at runtime (not committed) |

## Safety

- Kill/quit only for known apps (guide-gated). No free-text PID kill box.
- System processes (Defender, Explorer, svchost, Memory Compression) cannot be killed from the UI.
- Page 1 will not suggest quitting **Cursor** or **Python** (would stop this dashboard).
- Killing **Cursor** on page 2 closes the editor — the UI warns first.

## Privacy

- No accounts, no cloud sync, no outbound telemetry from this app
- Streamlit usage stats disabled in `.streamlit/config.toml`
- History stays in local `data/history.db` (gitignored)

## After editing `health/` modules

Fully restart Streamlit (**Ctrl+C**, then launch again). Hot-reload alone can leave a stale import in memory. See `docs/build-history.md`.

## License

MIT — see [LICENSE](LICENSE).
