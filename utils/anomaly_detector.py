"""
anomaly_detector.py
--------------------
Rule-based anomaly detection for SmartBinX.
Detects:
- Sudden category-count spikes (> 3x rolling average)
- Abnormal fill level jumps (> 15 % in a single tick)
"""

from collections import deque
from datetime import datetime


class AnomalyDetector:
    """
    Maintains rolling history of counts and fill levels per bin.
    Call `analyze()` every tick to discover anomalies.
    """

    WINDOW        = 10      # rolling window size for average
    SPIKE_FACTOR  = 3.0     # count must be > N × rolling average to trigger
    FILL_JUMP_PCT = 15.0    # fill increase per tick considered anomalous

    def __init__(self):
        # { bin_id: { category: deque([...]) } }
        self._count_history: dict[str, dict[str, deque]] = {}
        # { bin_id: float (last fill level) }
        self._fill_history:  dict[str, float] = {}
        self.alerts: list[dict] = []

    def _ensure_bin(self, bin_id: str, categories: list[str]):
        if bin_id not in self._count_history:
            self._count_history[bin_id] = {
                cat: deque(maxlen=self.WINDOW) for cat in categories
            }

    def analyze(self, bin_id: str, counts: dict, fill: float) -> list[dict]:
        """
        Analyse one tick for the given bin.
        Returns a list of new anomaly dicts triggered this tick.
        """
        categories   = list(counts.keys())
        self._ensure_bin(bin_id, categories)
        new_anomalies: list[dict] = []
        ts = datetime.now().strftime("%H:%M:%S")

        # ── Count spike check ────────────────────
        for cat, current in counts.items():
            history = self._count_history[bin_id].get(cat, deque(maxlen=self.WINDOW))
            if len(history) >= 3:
                avg = sum(history) / len(history)
                if avg > 0 and current > avg * self.SPIKE_FACTOR:
                    anomaly = {
                        "time":    ts,
                        "bin_id":  bin_id,
                        "type":    "count_spike",
                        "detail":  f"{cat.title()} spike: {current} items (avg {avg:.1f})",
                        "severity": "warning",
                    }
                    new_anomalies.append(anomaly)
            history.append(current)
            self._count_history[bin_id][cat] = history

        # ── Fill jump check ──────────────────────
        prev_fill = self._fill_history.get(bin_id)
        if prev_fill is not None:
            jump = fill - prev_fill
            if jump > self.FILL_JUMP_PCT:
                anomaly = {
                    "time":    ts,
                    "bin_id":  bin_id,
                    "type":    "fill_jump",
                    "detail":  f"Fill jumped +{jump:.1f}% (from {prev_fill:.1f}% to {fill:.1f}%)",
                    "severity": "critical",
                }
                new_anomalies.append(anomaly)
        self._fill_history[bin_id] = fill

        # Append to global log (keep bounded)
        self.alerts.extend(new_anomalies)
        if len(self.alerts) > 100:
            self.alerts = self.alerts[-100:]

        return new_anomalies

    def get_alerts(self, severity: str | None = None, limit: int = 20) -> list[dict]:
        data = self.alerts[-limit:]
        if severity:
            return [a for a in data if a["severity"] == severity]
        return data

    def clear(self):
        self.alerts.clear()
