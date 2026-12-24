<div align="center">

# ⚡ WattsCastByCrystelle

**Forecast building and household demand and find peak-load periods**

![Python](https://img.shields.io/badge/Python-3.11%2B-2176ae?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-web_app-fe6847?style=for-the-badge&logo=flask&logoColor=white)
![Model](https://img.shields.io/badge/Model-random_forest-fbb13c?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-b66d0d?style=for-the-badge)

![Dashboard](docs/dashboard.png)
</div>

```mermaid
flowchart LR
    A[Hourly CSV]:::b --> B[Forecast]:::y --> C[Peak window]:::o --> D[Advice]:::b
    classDef b fill:#2176ae,color:#fff
    classDef y fill:#fbb13c,color:#000
    classDef o fill:#fe6847,color:#fff
```

<details><summary><b>More screenshots</b></summary>

![Landing](docs/landing.png)
![Before import](docs/empty.png)
</details>

![More charts](docs/more.png)

**More Charts** adds pie, scatter, histogram, area, waterfall, funnel, radar, treemap and map views.
The map needs optional `lat` and `lon` columns (sample locations are made up).

## 🚀 Run it (Windows Command Prompt, in this folder)
```bat
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python app.py
```
Mac or Linux: use `python3` and `.venv/bin/python`.
Open http://127.0.0.1:5002 and import `sample_energy.csv`. Charts need internet.

## 📁 Files
`app.py` (pages and charts), `model.py` (forecast and analysis), `data.py` (sample data).

**CSV columns:** `timestamp, site, hvac_kw, lighting_kw, equipment_kw, ev_kw` (`site` is optional).
Each site needs at least 14 days of hourly rows with no gaps. Limit: 3 MB, 10 sites.

## 🔍 How it works
- A random forest uses hour, weekday, and demand a day and a week earlier.
- The last 24 hours are held back to measure forecast error.
- The peak window is the 3 highest consecutive hours of the next 24.
- Cost is energy × your tariff (default ₱12/kWh), without demand or other charges.
- The advisory assumes 15% of HVAC and 50% of EV load move out of the window, and does not model where they land.
- Analysis text follows fixed rules (not AI), with up to 576 combinations.

## 🐙 GitHub
Create an empty repository named `wattscast`, then:
```bash
git init
git add .
git commit -m "Add WattsCastByCrystelle"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/wattscast.git
git push -u origin main
```
On the upload page instead, add everything except `.venv` and `__pycache__`.

## 📜 License and limits
[MIT](LICENSE). Flask, pandas, NumPy and scikit-learn are BSD-style; Plotly.js is MIT; Inter uses the SIL OFL.
Sample data is synthetic. This is a local learning project with no login.
