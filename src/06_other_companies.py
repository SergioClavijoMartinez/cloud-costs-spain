# My company is only one example, so here I invent 5,000 different ones
# and look at how much each could save, to see if the conclusion holds
#
# Every company has between 5 and 200 servers. The type, the size, the part that
# is always on and the hours of the rest are random

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
HOURS = 730
COMPANIES = 5000
rng = np.random.default_rng(42)

prices = pd.read_csv(BASE / "results" / "equal_servers.csv")
prices = prices[(prices["place"] == "Spain") & (prices["chip"] == "Intel")]
prices = prices.pivot_table(index=["use_case", "vcpu"], columns=["cloud", "commitment"], values="usd_hour")
free = prices.xs("No commitment", axis=1, level=1)
year = prices.xs("1 year", axis=1, level=1)

rows = []
for i in range(COMPANIES):
    n = rng.integers(5, 201)
    kind = rng.integers(0, len(prices), n)
    always_share = rng.uniform(0.2, 0.9)
    always = rng.random(n) < always_share
    used = np.where(always, HOURS, rng.uniform(0.1, 0.9, n) * HOURS)[:, None]
    f, y = free.to_numpy()[kind], year.to_numpy()[kind]

    today = (HOURS * f).sum(axis=0)
    switch_off = (used * f).sum(axis=0)
    # each server takes the cheapest way of paying
    best = np.minimum(used * f, HOURS * y).sum(axis=0)
    for c, cloud in enumerate(free.columns):
        rows.append([i, cloud, n, always.mean(), 1 - switch_off[c] / today[c], 1 - best[c] / today[c]])

d = pd.DataFrame(rows, columns=["company", "cloud", "servers", "always_on", "switch_off", "total"])

table = d.groupby("cloud")["total"].quantile([0.05, 0.5, 0.95]).unstack()
table.columns = ["low_5pct", "middle", "high_5pct"]
table["switching_off_middle"] = d.groupby("cloud")["switch_off"].median()
table = (100 * table).round(1)
table.to_csv(BASE / "results" / "09_other_companies.csv", lineterminator="\n")
print(table)

d["group"] = pd.cut(d["always_on"], [0, 0.4, 0.6, 0.8, 1], labels=["less than 40%", "40-60%", "60-80%", "more than 80%"])
by_group = (100 * d.groupby(["group", "cloud"], observed=True)["total"].median()).round(1).unstack()
by_group.to_csv(BASE / "results" / "10_by_always_on.csv", lineterminator="\n")
print(by_group)

# ---------- chart ----------

COLORS = {"AWS": "#E08E0B", "Azure": "#1F6FB5", "Google": "#3C8D5A"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
fig, (left, right) = plt.subplots(1, 2, figsize=(9.5, 3.8), gridspec_kw={"width_ratios": [1.15, 1]})

what_if = pd.read_csv(BASE / "results" / "08_what_if.csv")
for cloud, w in what_if.groupby("cloud"):
    left.plot(w["used_pct"], w["saving_pct"], color=COLORS[cloud], lw=2, label=cloud)
left.set_ylim(0, 75)
left.set_xlabel("Hours used by the servers that are not always on (% of the month)")
left.set_ylabel("Saving (%)")
left.set_title("My company: it depends on the hours", loc="left", fontweight="bold")
left.legend(frameon=False, loc="lower left")

bins = np.arange(20, 71, 2)
for cloud, w in d.groupby("cloud"):
    right.hist(100 * w["total"], bins=bins, histtype="step", lw=2, color=COLORS[cloud])
example = what_if[what_if["used_pct"] == 30]["saving_pct"].mean()
right.axvline(example, color="#444444", lw=1, ls="--")
right.text(example + 0.8, right.get_ylim()[1] * 0.97, "my company", va="top", color="#444444")
right.set_yticks([])
right.spines["left"].set_visible(False)
right.set_xlabel("Saving (%)")
right.set_title(f"{COMPANIES:,} random companies", loc="left", fontweight="bold")
fig.tight_layout()
fig.savefig(BASE / "figures" / "other_companies.png", dpi=150)
