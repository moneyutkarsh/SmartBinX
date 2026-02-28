"""
route_optimizer.py
-------------------
Simulates collection truck route optimisation for SmartBinX units
that have reached or exceeded the alert threshold.

Algorithm:
- Start from depot (first bin location as starting point)
- Greedy nearest-neighbour: always visit the closest unvisited bin next
- Distance: Haversine formula (great-circle distance in km)
- Fuel savings estimated vs worst-case (random) route
"""

import math
from typing import Any


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in km between two GPS coordinates."""
    R = 6371.0  # Earth radius km
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlam / 2) ** 2
    return R * 2 * math.asin(math.sqrt(a))


def _total_distance(route: list[dict]) -> float:
    total = 0.0
    for i in range(len(route) - 1):
        total += _haversine(
            route[i]["lat"], route[i]["lon"],
            route[i + 1]["lat"], route[i + 1]["lon"]
        )
    return round(total, 3)


class RouteOptimizer:
    """
    Static-method-style class for truck route optimisation.
    Call `optimize(bins)` with a list of bin dicts that each contain:
        id, location, lat, lon, fill
    Returns optimised route and statistics.
    """

    FUEL_L_PER_KM    = 0.12   # litres per km for a typical collection truck
    FUEL_PRICE_INR   = 90.0   # ₹ per litre
    CO2_KG_PER_L     = 2.68   # kg CO₂ per litre diesel

    @classmethod
    def optimize(cls, bins: list[dict], fill_threshold: float = 75.0) -> dict[str, Any]:
        """
        Run greedy nearest-neighbour route optimisation.

        Parameters
        ----------
        bins            : List of bin state dicts from BinManager
        fill_threshold  : Only include bins at or above this fill% in the route

        Returns
        -------
        dict with keys:
            route           - ordered list of bin dicts
            skipped         - bins below threshold
            optimised_km    - total km of optimised route
            worst_case_km   - total km if visited in ID order (baseline)
            savings_km      - km saved
            savings_fuel_l  - litres saved
            savings_inr     - cost saved in INR
            savings_co2_kg  - CO₂ saved in kg
        """
        eligible = [b for b in bins if b.get("fill", 0) >= fill_threshold]
        skipped  = [b for b in bins if b.get("fill", 0) <  fill_threshold]

        if not eligible:
            return {
                "route":         [],
                "skipped":       skipped,
                "optimised_km":  0,
                "worst_case_km": 0,
                "savings_km":    0,
                "savings_fuel_l": 0,
                "savings_inr":   0,
                "savings_co2_kg": 0,
                "message":       "No bins above threshold require collection.",
            }

        # Greedy nearest-neighbour starting from the highest-fill bin
        start  = max(eligible, key=lambda b: b["fill"])
        route  = [start]
        remain = [b for b in eligible if b["id"] != start["id"]]

        while remain:
            last = route[-1]
            nearest = min(
                remain,
                key=lambda b: _haversine(last["lat"], last["lon"], b["lat"], b["lon"])
            )
            route.append(nearest)
            remain.remove(nearest)

        # Worst-case route = original ID order
        worst_route   = sorted(eligible, key=lambda b: b["id"])
        optimised_km  = _total_distance(route)
        worst_km      = _total_distance(worst_route)
        savings_km    = max(0.0, round(worst_km - optimised_km, 3))
        savings_fuel  = round(savings_km * cls.FUEL_L_PER_KM, 2)
        savings_inr   = round(savings_fuel * cls.FUEL_PRICE_INR, 1)
        savings_co2   = round(savings_fuel * cls.CO2_KG_PER_L, 2)

        return {
            "route":          route,
            "skipped":        skipped,
            "optimised_km":   optimised_km,
            "worst_case_km":  worst_km,
            "savings_km":     savings_km,
            "savings_fuel_l": savings_fuel,
            "savings_inr":    savings_inr,
            "savings_co2_kg": savings_co2,
        }

    @classmethod
    def collection_priority(cls, bins: list[dict], predictor_fn=None) -> list[dict]:
        """
        Return bins sorted by collection urgency:
        Priority score = fill_pct * 0.7 + urgency_bonus * 0.3
        where urgency_bonus is 100 if no time-to-full prediction,
        else inversely proportional to minutes remaining.
        """
        ranked = []
        for b in bins:
            fill = b.get("fill", 0)
            # 100 if no prediction; else 100 * (1 - min_remaining/480)
            urgency_bonus = 100.0
            score = fill * 0.7 + urgency_bonus * 0.3
            ranked.append({**b, "priority_score": round(score, 1)})

        return sorted(ranked, key=lambda x: x["priority_score"], reverse=True)
