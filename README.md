# NYC traffic collisions: where, when and what is involved

An analysis of police-reported motor vehicle collisions in New York City, 2023 through 2025, using the public
[Motor Vehicle Collisions - Crashes](https://data.cityofnewyork.us/Public-Safety/Motor-Vehicle-Collisions-Crashes/h9gi-nx95/about_data)
dataset from NYC Open Data, with a small D3 dashboard on top of the result tables.

It answers three questions:

1. **Where** do injury crashes concentrate, by corridor and by intersection?
2. **When** is a crash most likely to involve an injury: hour, weekday, season?
3. **What** is involved? Vehicle type is typed by hand in the source data, so it needs text cleaning before any count can be trusted.

## Findings

Of 273,484 crashes, 432 in every 1,000 injured or killed someone. 778 people were killed.

- **Where.** Ocean Ave in Brooklyn has the highest injury share of the 191 corridors with at least 300 crashes: 696 per 1,000 (95% interval 655 to 735). Nine of the top ten corridors are in Brooklyn.
- **When.** Crashes at 19:00 on weekdays are the most likely to involve an injury: 493 per 1,000 (483 to 503). The share is lowest around 03:00 on weekdays and 06:00 on weekends.
- **What.** Vehicle type moves the injury share far more than time or place. When the first vehicle listed is an e-scooter, 907 of every 1,000 crashes involve an injury (892 to 920), against 398 for a sedan or car.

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

