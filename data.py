"""Synthetic hourly demand for an office and a household."""
import numpy as np
import pandas as pd

ZONES = ["hvac_kw", "lighting_kw", "equipment_kw", "ev_kw"]


def make_demand(days=35, seed=4):
    rng = np.random.default_rng(seed)
    time = pd.date_range("2026-11-19", periods=days * 24, freq="h")
    h, work = time.hour.to_numpy(), np.where(time.dayofweek < 5, 1.0, 0.6)
    day = np.exp(-((h - 14) / 4.5) ** 2)
    shapes = [25 + 70 * day, 14 + 30 * day, 18 + 35 * day, 4 + 35 * np.exp(-((h - 15) / 2) ** 2)]
    sites = []
    for site, scale in [("Main Office Building", 1.0), ("Household", 0.03)]:
        df = pd.DataFrame({"timestamp": time, "site": site})
        for zone, shape in zip(ZONES, shapes):
            df[zone] = (shape * work * scale * rng.normal(1, 0.08, len(time))).clip(0).round(2)
        df["lat"], df["lon"] = (14.60, 121.00) if scale == 1 else (10.32, 123.90)  # made-up points
        sites.append(df)
    return pd.concat(sites)


if __name__ == "__main__":
    make_demand().to_csv("sample_energy.csv", index=False)
    print("Wrote sample_energy.csv")
