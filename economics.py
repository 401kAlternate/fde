"""Scenario calculator, not measured customer ROI."""
import argparse,json,math
def estimate(volume,baseline_seconds,review_seconds, hourly_cost,monthly_api_cost):
    values=(volume,baseline_seconds,review_seconds,hourly_cost,monthly_api_cost)
    if any(not math.isfinite(v) or v<0 for v in values): raise ValueError("Inputs must be finite and nonnegative")
    hours=volume*(baseline_seconds-review_seconds)/3600
    return {"type":"scenario_not_measured","hours_saved":hours,"gross_savings":hours*hourly_cost,"net_savings":hours*hourly_cost-monthly_api_cost}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("volume","baseline_seconds","review_seconds","hourly_cost","monthly_api_cost"): p.add_argument("--"+n.replace("_","-"),type=float,required=True)
    print(json.dumps(estimate(**vars(p.parse_args())),indent=2))
