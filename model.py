"""Forecasting, peak detection and rule-based analysis."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from data import ZONES


def features(series, when):
    """Hour, weekday, and demand at the same hour yesterday and last week."""
    return [when.hour, when.dayofweek, series[when - pd.Timedelta("24h")], series[when - pd.Timedelta("168h")]]


def predict(history, hours):
    times = history.index[168:]
    model = RandomForestRegressor(n_estimators=100, min_samples_leaf=2, random_state=1)
    model.fit([features(history, t) for t in times], history[times])
    series = history.copy()
    future = pd.date_range(history.index[-1] + pd.Timedelta("1h"), periods=hours, freq="h")
    for t in future:
        series[t] = model.predict([features(series, t)])[0]
    return series[future]


def forecast(df, horizon=48, tariff=12.0):
    total = df[ZONES].sum(axis=1)
    test = predict(total[:-24], 24)  # backtest: the model never sees these 24 hours
    actual = total[-24:]
    error = float(((test - actual).abs() / actual.clip(lower=0.1)).mean() * 100)
    ahead = predict(total, horizon)
    day = ahead[:24]
    end = int(day.rolling(3).sum().to_numpy()[2:].argmax()) + 2
    window = day.index[end - 2:end + 1]
    peak = float(day.max())
    levels = ["Peak-Load" if t in window else "Mid-Peak" if v >= 0.7 * peak else "Off-Peak" for t, v in day.items()]
    share = df[ZONES][-168:].sum() / df[ZONES][-168:].to_numpy().sum()
    zones = (share * day.sum()).to_dict()
    # Scenario: move 15% of HVAC and 50% of EV load out of the peak window
    moved = 0.15 * share["hvac_kw"] + 0.5 * share["ev_kw"]
    shifted = day.copy()
    shifted[window] *= 1 - moved
    saving = float((1 - shifted.max() / peak) * 100)
    return dict(actual=actual, test=test, ahead=ahead, day=day, levels=levels, zones=zones,
                current=float(total.iloc[-1]), updated=total.index[-1], peak=peak, peak_at=day.idxmax(),
                start=window[0], end=window[-1] + pd.Timedelta("1h"), cost=float(day.sum() * tariff),
                error=error, saving=saving)


def band(value, choices):
    return next(text for limit, text in choices if value <= limit)


def analyse(r):
    """4 accuracy x 4 peakiness x 3 trend x 4 zones x 3 times of day = 576 wordings."""
    ratio = r["peak"] / r["day"].mean()
    change = (r["day"].sum() / r["actual"].sum() - 1) * 100
    zone = max(r["zones"], key=r["zones"].get)
    name = {"hvac_kw": "HVAC", "lighting_kw": "lighting", "equipment_kw": "equipment", "ev_kw": "EV charging"}[zone]
    quality = band(r["error"], [(5, "very close"), (10, "reasonably close"), (20, "rough"), (np.inf, "unreliable")])
    shape = band(ratio, [(1.2, "a flat profile"), (1.5, "a mild peak"), (2, "a clear peak"), (np.inf, "a sharp peak")])
    trend = band(change, [(-5, "lower than"), (5, "similar to"), (np.inf, "higher than")])
    when = band(r["peak_at"].hour, [(11, "in the morning"), (17, "around midday or afternoon"), (23, "in the evening")])
    return {
        "Results": f"The next 24 hours show {shape}, reaching {r['peak']:.1f} kW {when}. "
                   f"The backtest was {quality} (average error {r['error']:.1f}%).",
        "Discussion": f"{name.capitalize()} is the largest load, so it is the first place to look for savings. "
                      "Zone figures are estimated from the last 7 days.",
        "Predictions": f"Expect {r['day'].sum():,.0f} kWh over the next day, {trend} the last 24 hours ({change:+.1f}%)."}
