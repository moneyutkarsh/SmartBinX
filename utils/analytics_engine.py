"""
analytics_engine.py
--------------------
Analyses historical detection CSV logs to generate:
- Peak disposal hours
- Most common waste type
- Daily trend summary
- Environmental impact calculations
- Recycling efficiency score
"""

import os
import pandas as pd
from datetime import datetime


# ──────────────────────────────────────────────
# CO₂ / energy constants (approximate averages)
# ──────────────────────────────────────────────
CO2_PER_KG = {
    "plastic":  1.5,   # kg CO₂ saved per kg plastic recycled vs landfill
    "paper":    0.9,
    "metal":    4.0,
    "organic":  0.5,
}
ENERGY_PER_KG = {
    "plastic":  5.5,   # kWh saved per kg
    "paper":    2.8,
    "metal":   14.0,
    "organic":  1.0,
}
AVG_ITEM_WEIGHT_KG = {
    "plastic": 0.05,
    "paper":   0.08,
    "metal":   0.12,
    "organic": 0.15,
}


def _load_csv(csv_path: str) -> pd.DataFrame:
    try:
        df = pd.read_csv(csv_path)
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        return df.dropna(subset=["timestamp"])
    except Exception:
        return pd.DataFrame(columns=["timestamp", "detected_class", "confidence"])


class AnalyticsEngine:
    """
    Stateless analytics helper.  All methods accept the absolute CSV path.
    """

    # ── Waste patterns ──────────────────────────
    def peak_disposal_hour(self, csv_path: str) -> str:
        """Return the hour of day (as string) with the most detections."""
        df = _load_csv(csv_path)
        if df.empty:
            return "N/A"
        df["hour"] = df["timestamp"].dt.hour
        peak_hr = int(df["hour"].value_counts().idxmax())
        suffix = "AM" if peak_hr < 12 else "PM"
        hr12   = peak_hr % 12 or 12
        return f"{hr12}:00 {suffix}"

    def most_common_waste(self, csv_path: str) -> str:
        df = _load_csv(csv_path)
        if df.empty:
            return "N/A"
        return str(df["detected_class"].value_counts().idxmax()).title()

    def daily_trend_summary(self, csv_path: str) -> pd.DataFrame:
        """Return date-aggregated counts per waste type."""
        df = _load_csv(csv_path)
        if df.empty:
            return pd.DataFrame()
        df["date"] = df["timestamp"].dt.date
        pivot = df.pivot_table(
            index="date",
            columns="detected_class",
            values="confidence",
            aggfunc="count",
        ).fillna(0)
        for col in ["plastic", "paper", "metal", "organic"]:
            if col not in pivot.columns:
                pivot[col] = 0
        return pivot.reset_index()

    def hourly_heatmap(self, csv_path: str) -> pd.DataFrame:
        """Return hour-of-day aggregated counts for a heatmap chart."""
        df = _load_csv(csv_path)
        if df.empty:
            return pd.DataFrame({"hour": list(range(24)), "count": [0] * 24})
        df["hour"] = df["timestamp"].dt.hour
        hourly = df.groupby("hour").size().reset_index(name="count")
        # Fill all 24 hours
        full = pd.DataFrame({"hour": list(range(24))})
        return full.merge(hourly, on="hour", how="left").fillna(0)

    # ── Environmental impact ─────────────────────
    def environmental_impact(self, counts: dict) -> dict:
        """
        Given cumulative counts per category, return:
        - kg_recycled per category and total
        - co2_saved_kg
        - energy_saved_kwh
        - recycling_efficiency_score (0–100 %)
        """
        total_items  = sum(counts.values())
        co2_total    = 0.0
        energy_total = 0.0
        kg_total     = 0.0

        for cat, cnt in counts.items():
            kg = cnt * AVG_ITEM_WEIGHT_KG.get(cat, 0.08)
            co2_total    += kg * CO2_PER_KG.get(cat, 1.0)
            energy_total += kg * ENERGY_PER_KG.get(cat, 3.0)
            kg_total     += kg

        # Efficiency = weighted score; organic contributes less to "recycled" metric
        recycling_weight = {
            "plastic": 1.0, "paper": 1.0, "metal": 1.0, "organic": 0.3,
        }
        recyclable = sum(
            counts.get(c, 0) * recycling_weight.get(c, 1.0)
            for c in counts
        )
        efficiency = round((recyclable / total_items * 100) if total_items else 0, 1)

        return {
            "kg_recycled":       round(kg_total, 2),
            "co2_saved_kg":      round(co2_total, 2),
            "energy_saved_kwh":  round(energy_total, 2),
            "recycling_efficiency": efficiency,
        }
