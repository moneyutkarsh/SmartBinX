"""
roi_calculator.py
-----------------
Calculates ROI metrics for the SmartBinX deployment:
- Annual savings from optimised collection routing
- Total cost of deployment
- Break-even (payback) period in months
- 5-year net benefit
"""


class ROICalculator:
    """
    All monetary values in Indian Rupees (INR) by default.
    Parameters are configurable so the dashboard can expose sliders.
    """

    DEFAULT_UNIT_COST_INR        = 25_000   # per SmartBinX unit
    DEFAULT_MAINTENANCE_INR      = 3_000    # per unit per year
    DEFAULT_COLLECTION_TRIPS_PA  = 365      # collection trips per year per bin
    DEFAULT_COST_PER_TRIP_INR    = 500      # fuel + driver cost per trip
    DEFAULT_ROUTE_SAVINGS_PCT    = 0.22     # 22% fewer km with optimised routing
    DEFAULT_LABOUR_SAVING_PCT    = 0.15     # 15% labour savings from predictive scheduling

    def __init__(
        self,
        num_bins:              int   = 5,
        unit_cost_inr:         float = DEFAULT_UNIT_COST_INR,
        maintenance_inr:       float = DEFAULT_MAINTENANCE_INR,
        collection_trips_pa:   int   = DEFAULT_COLLECTION_TRIPS_PA,
        cost_per_trip_inr:     float = DEFAULT_COST_PER_TRIP_INR,
        route_savings_pct:     float = DEFAULT_ROUTE_SAVINGS_PCT,
        labour_saving_pct:     float = DEFAULT_LABOUR_SAVING_PCT,
    ):
        self.num_bins            = num_bins
        self.unit_cost_inr       = unit_cost_inr
        self.maintenance_inr     = maintenance_inr
        self.collection_trips_pa = collection_trips_pa
        self.cost_per_trip_inr   = cost_per_trip_inr
        self.route_savings_pct   = route_savings_pct
        self.labour_saving_pct   = labour_saving_pct

    def compute(self) -> dict:
        """Return full ROI breakdown as a dict."""
        # ── Costs ───────────────────────────────
        capex          = self.num_bins * self.unit_cost_inr
        annual_opex    = self.num_bins * self.maintenance_inr

        # ── Savings ─────────────────────────────
        gross_collection_cost   = self.collection_trips_pa * self.cost_per_trip_inr * self.num_bins
        routing_saving          = gross_collection_cost * self.route_savings_pct
        labour_saving           = gross_collection_cost * self.labour_saving_pct
        total_annual_savings    = routing_saving + labour_saving

        # ── Net ─────────────────────────────────
        net_annual_saving       = total_annual_savings - annual_opex
        payback_months          = (capex / net_annual_saving * 12) if net_annual_saving > 0 else float("inf")
        five_year_net           = net_annual_saving * 5 - capex

        return {
            "capex_inr":              round(capex),
            "annual_opex_inr":        round(annual_opex),
            "gross_collection_inr":   round(gross_collection_cost),
            "routing_saving_inr":     round(routing_saving),
            "labour_saving_inr":      round(labour_saving),
            "total_annual_savings_inr": round(total_annual_savings),
            "net_annual_saving_inr":  round(net_annual_saving),
            "payback_months":         round(payback_months, 1) if payback_months != float("inf") else "N/A",
            "five_year_net_inr":      round(five_year_net),
            "roi_pct":                round(five_year_net / capex * 100, 1) if capex > 0 else 0,
        }
