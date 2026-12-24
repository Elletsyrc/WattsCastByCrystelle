"""WattsCastByCrystelle. Run with: python app.py"""
import pandas as pd
from flask import Flask, Response, redirect, render_template_string, request

from data import ZONES
from model import analyse, forecast

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024
store = {"df": None}
NAMES = ["HVAC Systems", "Lighting", "Equipment", "EV Charging"]
BLUE, SKY, ORANGE, GOLD, BROWN = "#2176ae", "#57b8ff", "#fe6847", "#fbb13c", "#b66d0d"

HEAD = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>WattsCastByCrystelle</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box}body{margin:0;background:#f1f3f7;color:#14181f;font:14px/1.5 Inter,system-ui,sans-serif}
.btn{display:inline-block;background:#fe6847;color:#fff;border:0;border-radius:7px;padding:10px 16px;font:600 14px Inter,system-ui;cursor:pointer;text-decoration:none}
.card{background:#fff;border-radius:10px;box-shadow:0 1px 5px #0002;padding:20px;min-width:0}
h1{font-size:28px;margin:0}h3{margin:0 0 8px;font-size:17px}
</style>"""

LANDING = HEAD + """<body style="background:#2176ae;color:#fff"><main style="max-width:900px;margin:auto;padding:12vh 24px">
<b>⚡ WattsCastByCrystelle</b><h1 style="font-size:clamp(32px,6vw,58px);line-height:1.15;margin:32px 0">See tomorrow’s peak before it reaches your bill.</h1>
<p style="font-size:18px">Import hourly readings for a building or home. Get a demand forecast, the peak-load window and practical next steps.</p>
<a class="btn" href="/dashboard">Open the dashboard</a></main>"""

PAGE = HEAD + """<style>
aside{position:fixed;inset:0 auto 0 0;width:234px;background:#2176ae;color:#fff;display:flex;flex-direction:column;padding:14px}
.brand{font-weight:700;font-size:15.5px;color:#fff;text-decoration:none;padding:10px 0 24px;border-bottom:1px solid #fff3;margin-bottom:18px}
nav a{display:block;color:#fff;text-decoration:none;padding:9px 14px;border-radius:7px;margin-bottom:6px;font-size:15px}
nav a.on{background:#57b8ff}
aside select{width:100%;margin-top:10px;background:#2176ae;color:#fff;border:1px solid #fff6;border-radius:6px;padding:8px}
main{margin-left:234px;padding:40px 42px}.top{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
.cards,.charts{display:grid;gap:21px;margin-top:28px}.cards{grid-template-columns:repeat(4,1fr)}.charts{grid-template-columns:repeat(3,1fr)}
.kpi{border-top:8px solid;padding-top:18px}.kpi b{display:block;font-size:27px;white-space:nowrap}small{color:#667}
.plot{height:270px}.empty{display:grid;place-content:center;color:#889}
.advice{border-left:5px solid #fe6847;margin-top:21px}section{display:none}section.on{display:block}
table{width:100%;border-collapse:collapse;margin-top:12px}td,th{text-align:left;padding:8px;border-bottom:1px solid #ddd}
@media(max-width:1000px){aside{position:static;width:auto}main{margin:0;padding:20px}.cards,.charts{grid-template-columns:1fr}}
</style><body>
<aside><a class="brand" href="/">⚡ WattsCastByCrystelle</a><nav>
{% for id,icon,label in [('overview','⌂','Forecast Overview'),('profiles','▥','Load Profiles'),('alerts','⚠','Peak Alerts'),('zones','▦','Building Zones'),('more','◔','More Charts'),('settings','⚙','Settings')] %}
<a href="#{{ id }}">{{ icon }}&nbsp; {{ label }}</a>{% endfor %}</nav>
<form id="f" style="margin-top:auto">
<select name="site" aria-label="Site" onchange="this.form.submit()">{% for s in sites %}<option value="{{ s }}" {{ 'selected' if s==site }}>Site: {{ s }}</option>{% else %}<option>Site: none yet</option>{% endfor %}</select>
<select name="horizon" aria-label="Horizon" onchange="this.form.submit()">{% for h in [24,48,72] %}<option value="{{ h }}" {{ 'selected' if h==horizon }}>Horizon: Next {{ h }} Hours</option>{% endfor %}</select></form></aside>
<main><div class="top"><div><h1>Energy-Consumption Forecasting</h1><p>Forecast building and household demand and identify peak-load periods.</p></div>
<div><form method="post" action="/upload" enctype="multipart/form-data" style="display:inline">
<label class="btn" style="background:#2176ae">Import CSV<input type="file" name="file" accept=".csv" hidden onchange="this.form.submit()"></label></form>
{% if r %}<a class="btn" href="/export?{{ request.query_string.decode() }}">⤓ Export Forecast</a>{% else %}<button class="btn" disabled style="opacity:.5">⤓ Export Forecast</button>{% endif %}</div></div>
{% if error %}<p role="alert" style="color:#c0341d">{{ error }}</p>{% endif %}

<section id="overview"><div class="cards">
{% for label,color,value,note in kpis %}<div class="card kpi" style="border-color:{{ color }}">{{ label }}<b>{{ value }}</b><small>{{ note }}</small></div>{% endfor %}</div>
<div class="charts">{% for id,title in [('line',horizon~'-Hour Demand Forecast (kW)'),('bars','Hourly Peak-Load Breakdown'),('zone','Demand by Zone (kWh)')] %}
<div class="card"><h3>{{ title }}</h3><div id="{{ id }}" class="plot {{ '' if r else 'empty' }}">{{ '' if r else 'Enter data first' }}</div></div>{% endfor %}</div>
<div class="card advice">⚠ <b>Peak-Load Advisory:</b> {{ advice }}</div>
<div class="card" style="margin-top:21px"><h3>Analysis</h3>{% for k in ['Results','Discussion','Predictions'] %}<p><b>{{ k }}.</b> {{ report[k] if r else 'Enter data first.' }}</p>{% endfor %}</div></section>

<section id="profiles"><div class="card" style="margin-top:28px"><h3>Average demand by weekday and hour (kW)</h3><div id="heat" class="plot {{ '' if r else 'empty' }}">{{ '' if r else 'Enter data first' }}</div></div>
<div class="card" style="margin-top:21px"><h3>Spread of demand by hour</h3><div id="box" class="plot {{ '' if r else 'empty' }}">{{ '' if r else 'Enter data first' }}</div></div></section>

<section id="alerts"><div class="card" style="margin-top:28px"><h3>Forecast hours above {{ limit or 'your limit' }}{{ ' kW' if limit }}</h3>
{% if not r %}Enter data first{% elif not limit %}Set an alert limit in Settings.{% elif not alerts %}No forecast hour is above the limit.{% else %}<table><tr><th>Time</th><th>kW</th></tr>{% for t,v in alerts %}<tr><td>{{ t }}</td><td>{{ v }}</td></tr>{% endfor %}</table>{% endif %}</div></section>

<section id="zones"><div class="card" style="margin-top:28px"><h3>Next 24 hours by zone</h3>{% if not r %}Enter data first{% else %}<table><tr><th>Zone</th><th>kWh</th><th>Share</th></tr>{% for n,v,p in table %}<tr><td>{{ n }}</td><td>{{ v }}</td><td>{{ p }}</td></tr>{% endfor %}</table>{% endif %}</div></section>

<section id="more"><div class="charts" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,430px),1fr))">
{% for id,title,why in more %}<div class="card"><h3>{{ title }}</h3><small>{{ why }}</small><div id="{{ id }}" class="plot {{ '' if id in charts else 'empty' }}">{{ '' if id in charts else ('Needs lat and lon columns' if r and id=='map' else 'Enter data first') }}</div></div>{% endfor %}</div></section>

<section id="settings"><div class="card" style="margin-top:28px"><h3>Settings</h3>
<p><label>Tariff (₱ per kWh) <input form="f" name="tariff" type="number" step="0.1" min="0" value="{{ tariff }}"></label></p>
<p><label>Alert limit (kW) <input form="f" name="limit" type="number" step="0.1" min="0" value="{{ limit or '' }}"></label></p>
<button form="f" class="btn">Save</button></div>
<form method="post" action="/reset"><p><button class="btn">Clear data</button></p></form></section></main>
<script src="https://cdn.jsdelivr.net/npm/plotly.js-dist-min@2.35.2/plotly.min.js"></script><script>
const charts={{ charts|tojson }};
function show(){const id=location.hash.slice(1)||'overview';
 document.querySelectorAll('section').forEach(s=>s.classList.toggle('on',s.id===id));
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('on',a.hash==='#'+id));
 for(const [k,c] of Object.entries(charts)){const el=document.getElementById(k);
  if(el.offsetParent)Plotly.react(el,c.data,{font:{family:'Inter',size:11},margin:{l:35,r:10,t:10,b:30},legend:{orientation:'h',y:1.15},...c.layout},{displayModeBar:false,responsive:true});}}
addEventListener('hashchange',show);show();
</script>"""


def build_charts(df, f):
    ahead, day, iso = f["ahead"], f["day"], lambda s: [str(t) for t in s.index]
    total = df[ZONES].sum(axis=1)
    line = lambda s, name, **style: {"x": iso(s), "y": s.round(1).tolist(), "name": name,
                                     "mode": "lines", "line": {"color": style.pop("color"), **style}}
    bars = [{"type": "bar", "name": level, "marker": {"color": color},
             "x": [str(t) for t, l in zip(day.index, f["levels"]) if l == level],
             "y": [round(v, 1) for v, l in zip(day, f["levels"]) if l == level]}
            for level, color in [("Off-Peak", BLUE), ("Mid-Peak", GOLD), ("Peak-Load", ORANGE)]]
    values = [round(f["zones"][z]) for z in ZONES]
    grid = total.groupby([total.index.dayofweek, total.index.hour]).mean().unstack()
    return {
        "line": {"data": [line(f["actual"], "Actual Demand", color=BLUE),
                          line(pd.concat([f["test"], ahead]), "Forecasted Demand", color=SKY, dash="dash")],
                 "layout": {"shapes": [{"type": "rect", "x0": str(f["start"]), "x1": str(f["end"]), "y0": 0, "y1": 1,
                                        "yref": "paper", "fillcolor": ORANGE, "opacity": .18, "line": {"width": 0}}]}},
        "bars": {"data": bars, "layout": {"xaxis": {"tickformat": "%H:%M"}}},
        "zone": {"data": [{"type": "bar", "orientation": "h", "x": values, "y": NAMES, "text": [f"{v} kWh" for v in values],
                           "textposition": "auto", "textangle": 0, "marker": {"color": [BLUE, SKY, BROWN, ORANGE]}}],
                 "layout": {"margin": {"l": 90, "r": 10, "t": 10, "b": 30}, "yaxis": {"autorange": "reversed"}}},
        "heat": {"data": [{"type": "heatmap", "z": grid.round(1).values.tolist(), "x": list(range(24)),
                           "y": [["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][d] for d in grid.index]}], "layout": {}},
        "box": {"data": [{"type": "box", "x": total.index.hour.tolist(), "y": total.round(1).tolist(),
                          "marker": {"color": BLUE}}], "layout": {}}}


MORE = [("pie", "Pie: energy by period", "How much of tomorrow’s energy falls in each period?"),
        ("scatter", "Scatter: HVAC and total demand", "Does total demand rise with HVAC?"),
        ("hist", "Histogram: demand levels", "How often is demand high?"),
        ("area", "Area: zones over 7 days", "What makes up the load over time?"),
        ("fall", "Waterfall: day-to-day change", "Which zones change between the last and next 24 hours?"),
        ("funnel", "Funnel: peak screening", "How many forecast hours are close to the peak?"),
        ("radar", "Radar: weekday and weekend", "How do average zone loads differ?"),
        ("tree", "Treemap: cost by zone", "Where does tomorrow’s energy cost go?"),
        ("map", "Map: sites", "Where are the sites, and which use the most?")]


def more_charts(df, f, everything, tariff):
    total, day = df[ZONES].sum(axis=1), f["day"]
    week, colors = df[ZONES][-168:], [BLUE, SKY, BROWN, ORANGE]
    levels = ["Off-Peak", "Mid-Peak", "Peak-Load"]
    weekend = df.index.dayofweek >= 5
    before = df[ZONES][-24:].sum()
    cost = [round(f["zones"][z] * tariff, 2) for z in ZONES]
    steps = [int(len(day)), int((day > day.mean()).sum()), int((day >= .7 * f["peak"]).sum()), int((day >= .9 * f["peak"]).sum())]
    one = lambda trace, **layout: {"data": [trace], "layout": layout}
    charts = {
        "pie": one({"type": "pie", "labels": levels, "sort": False, "marker": {"colors": [BLUE, GOLD, ORANGE]},
                    "values": [float(sum(v for v, l in zip(day, f["levels"]) if l == n)) for n in levels]}),
        "scatter": one({"type": "scatter", "mode": "markers", "x": df.hvac_kw.tolist(), "y": total.round(2).tolist(),
                        "marker": {"color": BLUE, "opacity": .5}}, xaxis={"title": {"text": "HVAC kW"}}, yaxis={"title": {"text": "Total kW"}}),
        "hist": one({"type": "histogram", "x": total.round(2).tolist(), "marker": {"color": SKY}},
                    xaxis={"title": {"text": "kW"}}, yaxis={"title": {"text": "Hours"}}),
        "area": {"data": [{"x": [str(t) for t in week.index], "y": week[z].tolist(), "name": n, "stackgroup": "a",
                           "mode": "lines", "line": {"color": c}} for z, n, c in zip(ZONES, NAMES, colors)], "layout": {}},
        "fall": one({"type": "waterfall", "x": [*NAMES, "Net change"], "measure": [*["relative"] * 4, "total"],
                     "y": [*[float(f["zones"][z] - before[z]) for z in ZONES], 0]}, yaxis={"title": {"text": "Change in kWh"}}),
        "funnel": one({"type": "funnel", "y": ["All hours", "Above average", "70%+ of peak", "90%+ of peak"], "x": steps,
                       "marker": {"color": colors}}, margin={"l": 100, "r": 10, "t": 10, "b": 30}),
        "radar": {"data": [{"type": "scatterpolar", "fill": "toself", "name": name, "theta": NAMES + NAMES[:1],
                            "r": (v := df[ZONES][mask].mean().fillna(0).round(2).tolist()) + v[:1], "line": {"color": c}}
                           for name, mask, c in [("Weekday", ~weekend, BLUE), ("Weekend", weekend, ORANGE)]],
                  "layout": {"margin": {"l": 70, "r": 70, "t": 40, "b": 30}}},
        "tree": one({"type": "treemap", "labels": NAMES, "parents": [""] * 4, "values": cost,
                     "texttemplate": "%{label}<br>₱%{value:,.0f}", "marker": {"colors": colors}})}
    if {"lat", "lon"} <= set(everything):
        s = everything.groupby("site").agg(lat=("lat", "first"), lon=("lon", "first"))
        s["kw"] = everything.set_index("site")[ZONES].sum(axis=1).groupby("site").mean()
        charts["map"] = one({"type": "scattergeo", "lat": s.lat.tolist(), "lon": s.lon.tolist(), "mode": "markers+text",
                             "text": [f"{n}: {v:.1f} kW avg" for n, v in s.kw.items()], "textposition": ["top center" if v == s.kw.max() else "bottom center" for v in s.kw],
                             "marker": {"color": ORANGE, "size": (10 + 24 * s.kw / s.kw.max()).tolist()}},
                            geo={"resolution": 50, "showland": True, "landcolor": "#dfe6ee", "showocean": True,
                                 "oceancolor": "#fff", "center": {"lat": float(s.lat.mean()), "lon": float(s.lon.mean())},
                                 "projection": {"scale": 9}})
    return charts


def settings():
    df = store["df"]
    sites = [] if df is None else df.groupby("site")[ZONES].sum().sum(axis=1).sort_values(ascending=False).index.tolist()
    site = request.args.get("site") if request.args.get("site") in sites else (sites[0] if sites else None)
    horizon = request.args.get("horizon", 48, type=int)
    horizon = horizon if horizon in (24, 48, 72) else 48
    tariff = max(request.args.get("tariff", 12.0, type=float), 0)
    part = df[df.site == site].set_index("timestamp") if sites else None
    return part, sites, site, horizon, tariff


@app.get("/")
def landing():
    return render_template_string(LANDING)


@app.get("/dashboard")
def dashboard(error=None):
    df, sites, site, horizon, tariff = settings()
    limit = request.args.get("limit", type=float)
    r, charts, report, alerts, table = None, {}, None, [], []
    values, notes = ["—"] * 4, ["Enter data first"] * 4
    advice = "Enter data first."
    if df is not None:
        r = forecast(df, horizon, tariff)
        charts, report = build_charts(df, r), analyse(r)
        charts.update(more_charts(df, r, store["df"], tariff))
        window = f"{r['start']:%H:%M} – {r['end']:%H:%M}"
        values = [f"{r['current']:.1f} kW", f"{r['peak']:.1f} kW", window, f"₱{r['cost']:,.0f}"]
        notes = [f"Last reading {r['updated']:%b %d, %H:%M}", f"Expected {r['peak_at']:%b %d, %H:%M}",
                 "3-hour duration", "Next 24 hours, energy only"]
        advice = (f"Shift non-essential HVAC and EV charging outside {window} to reduce peak demand "
                  f"by about {r['saving']:.0f}% (estimate).")
        alerts = [(f"{t:%b %d, %H:%M}", f"{v:.1f}") for t, v in r["ahead"].items() if limit and v > limit]
        total = sum(r["zones"].values())
        table = [(n, f"{r['zones'][z]:,.1f}", f"{r['zones'][z] / total:.0%}") for n, z in zip(NAMES, ZONES)]
    kpis = list(zip(["Current Demand", "Forecasted Peak", "Peak-Load Window", "Est. Daily Cost"],
                    [BLUE, ORANGE, GOLD, BROWN], values, notes))
    return render_template_string(PAGE, r=r, kpis=kpis, charts=charts, report=report, advice=advice, sites=sites,
                                  site=site, horizon=horizon, tariff=tariff, limit=limit, alerts=alerts,
                                  table=table, error=error, more=MORE)


@app.post("/upload")
def upload():
    try:
        df = pd.read_csv(request.files["file"])
        if "site" not in df:
            df["site"] = "My Site"
        df = df[["timestamp", "site", *ZONES, *[c for c in ("lat", "lon") if c in df]]].dropna()
        df["timestamp"] = pd.to_datetime(df.timestamp)
        df[ZONES] = df[ZONES].apply(pd.to_numeric)
        df = df.sort_values(["site", "timestamp"])
        if df.empty or (df[ZONES] < 0).any().any() or df.site.nunique() > 10:
            raise ValueError("Use non-negative readings and at most 10 sites.")
        for _, part in df.groupby("site"):
            steps = part.timestamp.diff().dropna()
            if len(part) < 336 or not (steps == pd.Timedelta("1h")).all():
                raise ValueError("Each site needs 14+ days of hourly rows with no gaps or repeats.")
        store["df"] = df
    except (ValueError, KeyError, TypeError) as problem:
        return dashboard(error=f"Couldn’t read that file. {problem}"), 400
    return redirect("/dashboard")


@app.get("/export")
def export():
    df, _, _, horizon, tariff = settings()
    if df is None:
        return redirect("/dashboard")
    ahead = forecast(df, horizon, tariff)["ahead"].round(2)
    return Response(ahead.rename_axis("timestamp").to_csv(header=["forecast_kw"]), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=forecast.csv"})


@app.post("/reset")
def reset():
    store["df"] = None
    return redirect("/dashboard")


if __name__ == "__main__":
    app.run(port=5002)
