"""Draft the README findings from the saved tables."""
from __future__ import annotations

import pandas as pd

from . import config as C
from .metrics import wilson


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(C.TABLES / f"{name}.csv", comment="#")


def _per1000(k, n):
    p, lo, hi = wilson(k, n)
    return float(p * 1000), float(lo * 1000), float(hi * 1000)


def draft() -> str:
    boro = _read("injury_share_by_borough")
    city = _per1000(boro["injury_crashes"].sum(), boro["crashes"].sum())
    corr = _read("corridors")
    top = corr.sort_values("injury_per_1000", ascending=False).iloc[0]
    hour = _read("injury_share_by_hour")
    h = hour.sort_values("per_1000", ascending=False).iloc[0]
    veh = _read("injury_share_by_vehicle")
    veh = veh[~veh["vehicle_group"].isin(["Other / unclear", "Not recorded"])]
    v = veh.sort_values("per_1000", ascending=False).iloc[0]
    sedan = veh.set_index("vehicle_group").loc["Sedan / car"] if "Sedan / car" in set(veh["vehicle_group"]) else None

    where = (f"About {top['injury_per_1000']:.0f} of every 1,000 crashes on {top['street'].title()} "
             f"({top['borough'].title()}) involved an injury (95% interval {top['per_1000_lo']:.0f} to "
             f"{top['per_1000_hi']:.0f}), compared with {city[0]:.0f} citywide, the highest of the "
             f"{len(corr):,} corridors with at least {C.MIN_CRASHES_CORRIDOR} crashes."
             + ("" if top["per_1000_lo"] > city[0] else
                " Its interval includes the citywide figure, so no corridor clearly stands out."))
    when = (f"Crashes at {int(h['hour']):02d}:00 on {h['day_type'].lower()}s were the most likely to involve "
            f"an injury: {h['per_1000']:.0f} per 1,000 (95% interval {h['per_1000_lo']:.0f} to "
            f"{h['per_1000_hi']:.0f}), against {city[0]:.0f} across all hours.")
    what = (f"When the first vehicle listed was {_article(v['vehicle_group'])} {v['vehicle_group'].lower()}, "
            f"{v['per_1000']:.0f} of every 1,000 crashes involved an injury (95% interval "
            f"{v['per_1000_lo']:.0f} to {v['per_1000_hi']:.0f})"
            + (f", compared with {sedan['per_1000']:.0f} when it was a sedan or car." if sedan is not None else "."))
    b = boro[boro["borough"] != "Not known"]
    spread = {"what vehicle was involved": veh["per_1000"].max() - veh["per_1000"].min(),
              "the time of day": hour["per_1000"].max() - hour["per_1000"].min(),
              "the borough": b["per_1000"].max() - b["per_1000"].min()}
    order = sorted(spread, key=spread.get, reverse=True)
    para = (
        f"Between {C.PERIOD_START[:4]} and {C.PERIOD_END[:4]}, about {city[0]/10:.0f} in every 100 police-reported "
        f"crashes in New York City hurt or killed someone. Of the three things this analysis looked at, the "
        f"chance of an injury changes most with {order[0]}, then {order[1]}, and least with {order[2]}. "
        f"For example, when {_article(v['vehicle_group'])} {v['vehicle_group'].lower()} was the first vehicle listed, "
        f"{v['per_1000']/10:.0f} crashes in 100 involved an injury; at {int(h['hour']):02d}:00 on "
        f"{h['day_type'].lower()}s, the hour with the highest share, it was {h['per_1000']/10:.0f} in 100. "
        f"These are shares of reported crashes, not risk per trip or per mile: a busy street or a common vehicle "
        f"will have more crashes simply because it is busy or common."
    )
    return "\n".join(["# Findings draft (edit before use)", "", "## Three findings", "",
                      f"- **Where.** {where}", f"- **When.** {when}", f"- **What.** {what}", "",
                      "## One paragraph for a non-technical reader", "", para, "",
                      "Ranges used for the 'changes most with' sentence (points per 1,000): "
                      + ", ".join(f"{k}: {v:.0f}" for k, v in spread.items()) + "."])


def _article(word: str) -> str:
    return "an" if word[:1].lower() in "aeiou" else "a"


def write() -> str:
    text = draft()
    (C.ROOT / "reports" / "findings_draft.md").write_text(text + "\n")
    return text
