"""
Rooms — one page per member of staff, opened from the lobby.

Everything a room shows comes from config.py, each agent's own settings and
the files they already keep in ~/.gbh. Nothing here writes or changes state.
"""

from __future__ import annotations

import json
from collections import deque
from datetime import datetime
from pathlib import Path

import config
from staff import clotilde as clotilde_mod
from staff import henckels as henckels_mod
from staff import jopling as jopling_mod

DATA_DIR = Path(config.GBH_DATA_DIR)

# Lobby order: the always-on staff first, then the schedule, then on call.
ORDER = [
    "gustave", "serge", "dimitri", "jopling", "henckels",
    "zero", "kovacs", "clotilde", "ludwig", "agatha", "ivan",
]


def _when(path: Path) -> str:
    """Last-run file written by an agent, as a short local time, or 'never'."""
    try:
        ts = datetime.fromisoformat(path.read_text().strip())
        return ts.strftime("%a %d %b, %H:%M")
    except Exception:
        return "never"


def _count_repos(root: str) -> int:
    try:
        return sum(1 for p in Path(root).iterdir() if (p / ".git").exists())
    except Exception:
        return 0


def _known_networks() -> int:
    try:
        return len(henckels_mod._known_networks())
    except Exception:
        return 0


def _backups() -> int:
    try:
        return sum(1 for p in Path(config.BACKUP_DIR).iterdir() if p.is_dir())
    except Exception:
        return 0


def _rooms() -> dict[str, dict]:
    """Built per request so settings and counts are always current."""
    return {
        "gustave": {
            "name": "Gustave", "role": "Concierge", "live": "server",
            "when": "Always on",
            "about": "Runs this front desk and writes your morning briefing: "
                     "vitals, git status, ports and the weather in one read.",
            "settings": [
                ("Front desk", "127.0.0.1:2525"),
                ("Morning briefing", "Type gbh in the terminal"),
                ("One-line status", "gbh compact"),
            ],
        },
        "serge": {
            "name": "Serge", "role": "File sorter", "live": "serge",
            "when": "Always on",
            "about": "Files everything that lands in your watched folders into "
                     "the right place, and keeps a log so any move can be undone.",
            "settings": [
                ("Watching", ", ".join(Path(d).name for d in config.SERGE_WATCH_DIRS)),
                ("Sorts into", ", ".join(config.SERGE_DESTINATIONS)),
                ("Undo", "gbh undo 3 puts back the last three"),
            ],
        },
        "dimitri": {
            "name": "Dimitri", "role": "Sentinel", "live": "dimitri",
            "when": "Always on",
            "about": "Keeps watch on the ports you care about, health-check "
                     "addresses, log files and processes, and tells you when one changes.",
            "settings": [
                ("Ports", ", ".join(str(p) for p in config.PERMANENT_PORTS) or "None set"),
                ("Health checks", str(len(config.HEALTH_CHECK_URLS))),
                ("Log files", str(len(config.PERMANENT_LOGS))),
                ("Processes", str(len(config.WATCHDOG_PROCESSES))),
            ],
        },
        "jopling": {
            "name": "Jopling", "role": "Enforcer", "live": "jopling",
            "when": "Always on",
            "about": "Speaks up when a process runs away with the processor "
                     "or memory, before the fans do.",
            "settings": [
                ("Processor", f"Over {jopling_mod.CPU_THRESHOLD:.0f}% for "
                              f"{jopling_mod.CPU_WINDOW_SEC // 60} minutes"),
                ("Memory", f"Over {jopling_mod.RAM_THRESHOLD:.0f}% in use"),
                ("Checks", f"Every {jopling_mod.CHECK_INTERVAL} seconds"),
                ("Leaves alone", ", ".join(sorted(jopling_mod.WHITELIST))),
            ],
        },
        "henckels": {
            "name": "Henckels", "role": "Network", "live": "henckels",
            "when": "Always on",
            "about": "Checks the connection and Wi-Fi, and tells you when you drop, "
                     "come back, or join a network he hasn't seen before.",
            "settings": [
                ("Checks", f"Every {henckels_mod.CHECK_INTERVAL} seconds"),
                ("Known networks", str(_known_networks())),
            ],
        },
        "zero": {
            "name": "Zero", "role": "Cleanup", "live": None,
            "when": "Every few minutes, and when you ask",
            "about": "Sweeps old screenshots off the Desktop, archives downloads "
                     "you haven't touched, and flags very large files.",
            "settings": [
                ("Screenshots", f"Swept after {config.SCREENSHOT_MAX_AGE_DAYS} day(s)"),
                ("Old downloads", f"Untouched for {config.OLD_DOWNLOADS_DAYS} days"),
                ("Large files", f"Over {config.LARGE_FILE_THRESHOLD_MB} MB"),
                ("Trash warning", f"Over {config.TRASH_WARN_GB} GB"),
            ],
        },
        "kovacs": {
            "name": "Kovacs", "role": "Git officer", "live": None,
            "when": "Daily at 8 pm",
            "about": "Looks through your repos each evening for work you haven't "
                     "committed or pushed, and sends one summary. Never during the day.",
            "settings": [
                ("Looks in", config.PROJECTS_DIR.replace(str(Path.home()), "~")),
                ("Repos there", str(_count_repos(config.PROJECTS_DIR))),
            ],
        },
        "clotilde": {
            "name": "Clotilde", "role": "Cache sweeper", "live": None,
            "when": "Daily at 3 am",
            "about": "Clears the npm, pip, Homebrew and Xcode caches once they "
                     "grow past their limits.",
            "settings": [
                ("Limits", ", ".join(f"{k} {v} MB" for k, v in clotilde_mod.THRESHOLDS.items())),
                ("Last sweep", _when(DATA_DIR / "clotilde_last_run.txt")),
            ],
        },
        "ludwig": {
            "name": "Ludwig", "role": "Inspector", "live": None,
            "when": "Sundays at 10 am",
            "about": "A weekly health check: outdated Homebrew packages, disk health, "
                     "large files and downloads piling up. One digest, once a week.",
            "settings": [
                ("Last inspection", _when(DATA_DIR / "ludwig_last_run.txt")),
            ],
        },
        "agatha": {
            "name": "Agatha", "role": "Archivist", "live": None,
            "when": "On call",
            "about": "Packs finished projects into the archive and backs up your "
                     "dotfiles, so nothing is lost when you set up a new Mac.",
            "settings": [
                ("Archive", config.ARCHIVE_DIR.replace(str(Path.home()), "~")),
                ("Dotfiles", ", ".join(Path(d).name for d in config.DOTFILES_TO_BACKUP)),
                ("Backups kept", str(_backups())),
            ],
        },
        "ivan": {
            "name": "Ivan", "role": "Focus mode", "live": None,
            "when": "On call",
            "about": "Turns your distracting sites away for as long as you choose. "
                     "No password, and nothing to switch back off.",
            "settings": [
                ("Turns away", f"{len(config.FOCUS_BLOCKLIST)} sites"),
            ],
            "blocklist": list(config.FOCUS_BLOCKLIST),
        },
    }


def recent_notes(name: str, n: int = 8) -> list[dict]:
    """The last n notifications this agent sent, newest first."""
    path = DATA_DIR / "notify_audit.jsonl"
    if not path.exists():
        return []
    out: deque = deque(maxlen=n)
    try:
        with open(path) as f:
            for line in f:
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                if rec.get("staff") != name or rec.get("probe"):
                    continue
                try:
                    ts = datetime.fromisoformat(rec["ts"]).astimezone()
                    when = ts.strftime("%a %d %b, %H:%M")
                except Exception:
                    when = ""
                out.append({"when": when, "message": str(rec.get("message", ""))})
    except Exception:
        return []
    return list(reversed(out))


def room_context(slug: str) -> dict | None:
    rooms = _rooms()
    room = rooms.get(slug)
    if room is None:
        return None
    i = ORDER.index(slug)
    prev_slug, next_slug = ORDER[i - 1], ORDER[(i + 1) % len(ORDER)]
    return {
        **room,
        "slug": slug,
        "notes": recent_notes(room["name"]),
        "prev": {"slug": prev_slug, "name": rooms[prev_slug]["name"]},
        "next": {"slug": next_slug, "name": rooms[next_slug]["name"]},
    }
