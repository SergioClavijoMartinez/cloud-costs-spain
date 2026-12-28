# Saves the prices of this month, to see later how they change
# GitHub runs it alone every month, after downloading everything again

import sys
from datetime import date
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent.parent
HISTORY = BASE / "data" / "history"
KEYS = ["cloud", "place", "machine", "commitment"]


def problems(new, last):
    """If a website changes something it is better to save nothing"""
    found = []
    spain = new[(new["place"] == "Spain") & (new["commitment"] == "No commitment")]
    for cloud in ["AWS", "Azure", "Google"]:
        n = spain.loc[spain["cloud"] == cloud, "machine"].nunique()
        if n != 30:
            found.append(f"{cloud} has {n} servers in Spain and it should have 30")
    if new.duplicated(KEYS).any():
        found.append("there are repeated prices")
    if last is not None:
        both = new.merge(last, on=KEYS, suffixes=("", "_before"))
        ratio = both["usd_hour"] / both["usd_hour_before"]
        if not ratio.between(0.5, 2).all():
            found.append(f"{(~ratio.between(0.5, 2)).sum()} prices are half or double, too strange")
        if len(both) < 0.95 * len(last):
            found.append(f"{len(last) - len(both)} prices have disappeared")
    return found


def changes(files):
    """Only the prices that are different from the month before"""
    parts = []
    for before, after in zip(files, files[1:], strict=False):
        both = pd.read_csv(after).merge(pd.read_csv(before), on=KEYS, suffixes=("", "_before"))
        both["change_pct"] = (100 * (both["usd_hour"] / both["usd_hour_before"] - 1)).round(2)
        both.insert(0, "month", after.stem)
        parts.append(both[both["change_pct"] != 0])
    columns = ["month", *KEYS, "usd_hour_before", "usd_hour", "change_pct"]
    return pd.concat(parts)[columns] if parts else pd.DataFrame(columns=columns)


def main():
    HISTORY.mkdir(parents=True, exist_ok=True)
    path = HISTORY / f"{date.today():%Y-%m}.csv"
    files = [f for f in sorted(HISTORY.glob("????-??.csv")) if f != path]
    last = pd.read_csv(files[-1]) if files else None

    new = pd.read_csv(BASE / "results" / "equal_servers.csv")[[*KEYS, "usd_hour"]].sort_values(KEYS).round(6)
    bad = problems(new, last)
    if bad:
        sys.exit("Nothing saved:\n- " + "\n- ".join(bad))
    new.to_csv(path, index=False, lineterminator="\n")

    table = changes([*files, path])
    table.to_csv(HISTORY / "changes.csv", index=False, lineterminator="\n")
    this_month = table[table["month"] == path.stem]
    print(f"{path.name}: {len(new):,} prices, {len(this_month):,} different from the month before")


if __name__ == "__main__":
    main()
