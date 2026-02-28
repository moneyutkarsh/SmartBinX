"""
bin_manager.py
--------------
Manages simulation state for multiple SmartBinX units.
Each bin has an ID, location, fill level, and per-category detection counts.
Supports alert thresholds, alert log, and session-level state management.
"""

import random
import time
from datetime import datetime

# ──────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────
ALERT_WARN_THRESHOLD     = 85   # % fill – warning alert
ALERT_CRITICAL_THRESHOLD = 95   # % fill – critical alert

BIN_DEFINITIONS = [
    {"id": "BIN-001", "location": "Main Entrance Plaza",     "lat": 28.6129, "lon": 77.2295},
    {"id": "BIN-002", "location": "Food Court Zone A",       "lat": 28.6135, "lon": 77.2310},
    {"id": "BIN-003", "location": "Residential Block C",     "lat": 28.6122, "lon": 77.2280},
    {"id": "BIN-004", "location": "Shopping Mall Parking",   "lat": 28.6140, "lon": 77.2320},
    {"id": "BIN-005", "location": "City Park East Gate",     "lat": 28.6118, "lon": 77.2265},
]

CATEGORIES = ["plastic", "paper", "metal", "organic"]


def _random_fill() -> float:
    """Return a biased random fill level (some bins intentionally near-full)."""
    weights = [0.3, 0.3, 0.2, 0.1, 0.1]          # distributed across 5 bins
    buckets = [
        random.uniform(10, 50),
        random.uniform(40, 70),
        random.uniform(60, 85),
        random.uniform(82, 94),
        random.uniform(90, 100),
    ]
    return round(random.choices(buckets, weights=weights)[0], 1)


def _random_counts() -> dict:
    return {cat: random.randint(0, 40) for cat in CATEGORIES}


# ──────────────────────────────────────────────
# BinManager
# ──────────────────────────────────────────────
class BinManager:
    """
    Manages state for all simulated SmartBinX units.
    Designed to be stored in Streamlit's session_state.
    """

    def __init__(self):
        self.bins: dict[str, dict] = {}
        self.alert_log: list[dict] = []
        self._last_update: float = 0
        self._init_bins()

    # ── Initialisation ──────────────────────────
    def _init_bins(self):
        for defn in BIN_DEFINITIONS:
            self.bins[defn["id"]] = {
                "id":       defn["id"],
                "location": defn["location"],
                "lat":      defn["lat"],
                "lon":      defn["lon"],
                "fill":     _random_fill(),
                "counts":   _random_counts(),
                "last_seen": datetime.now().strftime("%H:%M:%S"),
            }

    # ── Live update ─────────────────────────────
    def tick(self, active_bin_id: str | None = None, live_counts: dict | None = None, live_fill: float | None = None):
        """
        Advance simulation by one tick.
        - For the active (live) bin, apply real inference counts if provided.
        - For other bins, apply small random increments to simulate activity.
        """
        now = time.time()
        if now - self._last_update < 2:          # throttle to every 2 s
            return
        self._last_update = now

        for bid, bin_state in self.bins.items():
            if bid == active_bin_id and live_counts is not None:
                # Apply real detection data
                for cat, cnt in live_counts.items():
                    bin_state["counts"][cat] = max(bin_state["counts"].get(cat, 0) + cnt, 0)
                if live_fill is not None:
                    bin_state["fill"] = round(float(live_fill), 1)
            else:
                # Simulate gradual fill
                delta = random.uniform(0, 0.5)
                bin_state["fill"] = min(100.0, round(bin_state["fill"] + delta, 1))
                cat = random.choice(CATEGORIES)
                bin_state["counts"][cat] = bin_state["counts"].get(cat, 0) + random.randint(0, 1)

            bin_state["last_seen"] = datetime.now().strftime("%H:%M:%S")
            self._check_alerts(bin_state)

    # ── Alert engine ────────────────────────────
    def _check_alerts(self, bin_state: dict):
        fill = bin_state["fill"]
        bid  = bin_state["id"]
        loc  = bin_state["location"]
        ts   = datetime.now().strftime("%H:%M:%S")

        if fill >= ALERT_CRITICAL_THRESHOLD:
            level = "CRITICAL"
        elif fill >= ALERT_WARN_THRESHOLD:
            level = "WARNING"
        else:
            return

        # Deduplicate – only log if the last entry for this bin has a different level
        last = next((a for a in reversed(self.alert_log) if a["bin_id"] == bid), None)
        if last and last["level"] == level:
            return

        self.alert_log.append({
            "time":     ts,
            "bin_id":   bid,
            "location": loc,
            "fill":     fill,
            "level":    level,
        })

        # Keep log bounded
        if len(self.alert_log) > 50:
            self.alert_log = self.alert_log[-50:]

    # ── Accessors ───────────────────────────────
    def get_bin(self, bin_id: str) -> dict:
        return self.bins.get(bin_id, {})

    def get_all_bins(self) -> list[dict]:
        return list(self.bins.values())

    def get_alerts(self, level: str | None = None) -> list[dict]:
        if level:
            return [a for a in self.alert_log if a["level"] == level]
        return list(self.alert_log)

    def bin_ids(self) -> list[str]:
        return list(self.bins.keys())

    def bin_labels(self) -> list[str]:
        return [f"{b['id']} — {b['location']}" for b in self.bins.values()]
