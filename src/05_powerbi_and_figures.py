# Prepares the Excel file that Power BI reads and the two charts of the README

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).resolve().parent.parent
prices = pd.read_csv(BASE / "results" / "equal_servers.csv")

# ---------- Power BI ----------
# one big table with the prices and four small ones to filter

keys = ["use_case", "chip", "vcpu", "memory_gb"]
servers = prices[keys].drop_duplicates().reset_index(drop=True)
servers.insert(0, "server_id", servers.index + 1)
servers["server"] = (servers["use_case"] + " " + servers["vcpu"].astype(str) + " cores / "
                     + servers["memory_gb"].astype(str) + " GB")

fact = prices.merge(servers, on=keys)[["server_id", "cloud", "place", "commitment", "machine", "usd_hour"]]
fact = fact.rename(columns={"place": "region"})

regions = pd.DataFrame({"region": ["Spain", "Germany", "France", "UK", "Ireland", "Belgium", "US East"],
                        "region_order": range(1, 8)})
commitments = pd.DataFrame({"commitment": ["No commitment", "1 year", "3 years"], "commitment_order": [1, 2, 3]})
clouds = pd.DataFrame({"cloud": ["AWS", "Azure", "Google"]})

(BASE / "powerbi").mkdir(exist_ok=True)
with pd.ExcelWriter(BASE / "powerbi" / "model.xlsx") as x:
    for name, d in [("Prices", fact), ("Servers", servers), ("Regions", regions),
                    ("Commitments", commitments), ("Clouds", clouds)]:
        d.to_excel(x, sheet_name=name, index=False)

# ---------- charts ----------

COLORS = {"AWS": "#E08E0B", "Azure": "#1F6FB5", "Google": "#3C8D5A"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
(BASE / "figures").mkdir(exist_ok=True)

# the bill of the company, step by step
bill = pd.read_csv(BASE / "results" / "07_company_bill.csv").set_index("cloud")
steps = ["start_usd_month", "switch_off", "plus_1_year", "plus_arm"]
labels = ["Today", "Switch off what\nis not used", "+ 1 year\ncommitment", "+ web servers\nto Arm chips"]
fig, ax = plt.subplots(figsize=(9, 4.3))
for i, cloud in enumerate(bill.index):
    bars = ax.bar([k + (i - 1) * 0.27 for k in range(4)], bill.loc[cloud, steps], 0.25,
                  color=COLORS[cloud], label=cloud)
    ax.bar_label(bars, [f"{v / 1000:.1f}k" for v in bill.loc[cloud, steps]], fontsize=8.5, padding=2)
ax.set_xticks(range(4), labels)
ax.set_yticks([])
ax.spines["left"].set_visible(False)
ax.set_title("The same company can pay less than half ($ per month)", loc="left", fontweight="bold")
ax.legend(frameon=False, ncols=3, loc="upper right")
fig.tight_layout()
fig.savefig(BASE / "figures" / "company_bill.png", dpi=150)

# Spain against the other regions
spain = pd.read_csv(BASE / "results" / "05_spain_vs_others.csv")
fig, axes = plt.subplots(1, 3, figsize=(9, 3), sharex=True)
for ax, (cloud, d) in zip(axes, spain.groupby("cloud")):
    d = d.sort_values("spain_pct_more", ascending=False)
    bars = ax.barh(d["place"], d["spain_pct_more"], color=COLORS[cloud])
    ax.bar_label(bars, [f"{v:+.0f}%" if round(v) else "same" for v in d["spain_pct_more"]], padding=3, fontsize=9)
    ax.axvline(0, color="#444444", lw=0.8)
    ax.set_title(cloud, loc="left", fontweight="bold")
    ax.set_xlim(-13, 25)
    ax.set_xticks([])
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.tick_params(left=False)
fig.suptitle("Price of Spain compared with...", x=0.01, ha="left", fontweight="bold")
fig.tight_layout()
fig.savefig(BASE / "figures" / "spain_vs_others.png", dpi=150)
print("done")
