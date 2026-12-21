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

