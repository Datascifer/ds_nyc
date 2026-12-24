# NYC traffic collisions: where, when and what is involved

[![Architecture diagram](https://gitdiagram.com/diagram-badge.svg)](https://gitdiagram.com/datascifer/ds_nyc?utm_source=readme&utm_medium=badge)

A complete data science project by Datascifer, from raw download to dashboard: data checks and cleaning, SQL metrics
with confidence intervals, text cleaning, spatial clustering, a street network, two models scored on a held-out year,
and a D3 dashboard over the result tables. Every number below is rebuilt by the notebooks and covered by 85 tests.

The subject is police-reported motor vehicle collisions in New York City, 2023 through 2025, from the public
[Motor Vehicle Collisions - Crashes](https://data.cityofnewyork.us/Public-Safety/Motor-Vehicle-Collisions-Crashes/h9gi-nx95/about_data)
dataset on NYC Open Data.

It answers three questions:

1. **Where** do injury crashes concentrate, by corridor and by intersection?
2. **When** is a crash most likely to involve an injury: hour, weekday, season?
3. **What** is involved? Vehicle type is typed by hand in the source data, so it needs text cleaning before any count can be trusted.

## Findings

Of 273,484 crashes, 432 in every 1,000 injured or killed someone. 778 people were killed.

- **Where.** Ocean Ave in Brooklyn has the highest injury share of the 191 corridors with at least 300 crashes: 696 per 1,000 (95% interval 655 to 735). Nine of the top ten corridors are in Brooklyn. The order within the top ten is not firm: their intervals overlap.
- **When.** Crashes at 19:00 on weekdays are the most likely to involve an injury: 493 per 1,000 (483 to 503). The share is lowest around 03:00 on weekdays and 06:00 on weekends.
- **What.** Vehicle type moves the injury share far more than time or place. When the first vehicle listed is an e-scooter, 907 of every 1,000 crashes involve an injury (892 to 920), against 398 for a sedan or car. E-bikes (898) and bicycles (882) are close behind.

These are shares of reported crashes, not risk per trip or per mile. A crash involving a bike or scooter is probably more likely to be reported when someone is hurt.

![Dashboard](reports/figures/dashboard.png)

![Injury share by hour](reports/figures/1_injury_by_hour.png)

![Injury share by vehicle type](reports/figures/4_injury_by_vehicle.png)

## Dashboard

`dashboard/` is a static page (D3 v7, no build step) that reads the CSV files in `reports/tables/`:
headline numbers, injury share by hour, crashes per month, the distribution of daily crashes with a density curve,
and injury share by borough, vehicle type and corridor with 95% intervals.

```bash
python -m http.server
# open http://localhost:8000/dashboard/
```

Colors are the Okabe-Ito blue and orange, which stay distinct under common color-vision deficiencies. The page follows
the system light or dark theme. Charts are SVG; the static figures in `reports/figures/` are saved at 220 dpi.

## Data

| Item | Detail |
|---|---|
| Source | NYC Open Data, dataset `h9gi-nx95`, published by the NYPD |
| Unit | One row per police-reported crash |
| Period | 1 January 2023 to 31 December 2025 |
| Pulled | 21 December 2026, 273,484 rows, 66.5 MB |
| SHA-256 | `16ce870a88f90cf319ee6b7c946e3ccdc74ec305c5aa1ebac205bdd9c6508f79` |

Known problems, and what the project does about each:

- **Missing coordinates.** 17,851 crashes (6.5%) have blank, zero or out-of-city coordinates. They stay in the time analysis and are left out of the maps.
- **Blank borough.** 64,023 crashes (23%) have no borough. 51,129 are filled from the 5 nearest crashes that have one (99.9% accurate on a hold-out). The remaining 12,894 are shown as "Not known".
- **"Unspecified" contributing factors.** 19% of crashes. Reported as their own category.
- **Hand-typed vehicle types.** 792 spellings of the first vehicle's type, mapped to 15 types plus "Other / unclear" (0.16% of rows) and "Not recorded".
- **Partial intersections.** 53% of crashes name both an on-street and a cross-street; only those form intersections in the street network.
- **Injury subtotals.** In 6,908 rows the pedestrian, cyclist and motorist counts do not add up to the total. The total is used.
- **No exposure data.** There is no traffic volume, so every rate is per crash. A corridor can rank high because it is busy.

## Metrics

| Metric | Definition |
|---|---|
| Injury share | Crashes with at least one person injured or killed, per 1,000 crashes, with a 95% Wilson interval |
| Severe crash | At least one person killed, or at least 3 injured. A proxy: the data has no severity field. 9,509 crashes |
| Corridor rank | A street within one borough, ranked by injury share, only with at least 300 crashes |

Each metric is one query in `sql/`, run with DuckDB. A test checks that every query uses the same injury definition.

## Method

| Notebook | What it does | Tools |
|---|---|---|
| `01_load_and_clean` | Checks the raw file against its hash, checks fields and ranges, counts each fix, writes Parquet | pandas, DuckDB |
| `02_metrics_and_charts` | Runs the metric queries; charts by hour, month and borough | SQL, Matplotlib |
| `03_vehicle_text` | Maps vehicle type spellings to a short list with aliases, keyword rules and edit distance | NLTK |
| `04_hotspots_geo` | Clusters injury crashes (40 m, at least 30 crashes) and checks each cluster's spread | scikit-learn, GeoPy |
| `05_street_network` | Streets as nodes, intersections as edges; ranks corridors | networkx |
| `06_models` | Daily count model and an injury classifier, trained on 2023-2024, tested on 2025 | statsmodels, scikit-learn |

Hot spots: 158 clusters hold 5.9% of mapped injury crashes. The largest is Cross Island Pkwy & Hempstead Ave in Queens (112 injury crashes).

### Model results on 2025

| Model | Result | Baseline |
|---|---|---|
| Daily crashes (negative binomial) | MAE 27.5 crashes/day, bias +22.7 | MAE 24.4 |
| Injury classifier (logistic) | AUC 0.670, Brier 0.216 | AUC 0.545, Brier 0.245 |

The count model is worse than the baseline. Crashes fell about 6% from 2024 to 2025, and a model fitted on 2023-2024
over-predicts on average; last year's average is simply closer. The classifier beats its baseline but is still weak,
which is expected without speed, weather or traffic volume.

## Limits

- Nothing here is causal.
- It does not measure risk per trip or per mile.
- It covers police-reported crashes only.
- Vehicle type mapping is not perfect. Against 200 labelled spellings (`labels/vehicle_labels.csv`) it gets 81.5% of spellings right (95% interval 75.5% to 86.3%), covering 99.8% of rows: 92% on the 100 most common spellings, 71% on 100 rare ones. The rules were not tuned to these labels.

## Run it

```bash
git clone https://github.com/Datascifer/ds_nyc.git
cd ds_nyc
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m src.download
pytest
for n in notebooks/0*.ipynb; do jupyter nbconvert --to notebook --execute --inplace "$n"; done
```

Python 3.12 or newer. The download is six pages of 50,000 rows; the notebooks take about a minute.
`python -m src.download --synthetic` writes fake data with the real schema for an offline run; charts made from it are stamped SYNTHETIC.

## Layout

```
src/         config, download, clean, text, geo, graph, metrics, models, plots, findings, synthetic
sql/         one file per metric
notebooks/   01 to 06, in order
tests/       pytest checks for cleaning, text mapping, queries, geo, graph and models
dashboard/   index.html, style.css, app.js
reports/     figures/, tables/, findings.md
labels/      200 labelled vehicle type spellings
data/        not committed; rebuilt by src.download
```

Author: Datascifer. Code: MIT. Data: NYC Open Data terms of use.
