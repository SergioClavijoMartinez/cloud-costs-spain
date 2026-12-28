# checks of the results, some of them calculated again in another way

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

BASE = Path(__file__).resolve().parent.parent
prices = pd.read_csv(BASE / "results" / "equal_servers.csv")
spain = prices[prices["place"] == "Spain"]


def result(name):
    return pd.read_csv(BASE / "results" / f"{name}.csv")


def test_the_same_30_servers_in_the_three_clouds():
    assert (spain.groupby(["cloud", "commitment"])["machine"].nunique() == 30).all()


def test_no_repeated_prices():
    assert not prices.duplicated(["cloud", "place", "machine", "commitment"]).any()


def test_a_longer_commitment_is_always_cheaper():
    t = prices.pivot(index=["cloud", "place", "machine"], columns="commitment", values="usd_hour").dropna()
    assert (t["1 year"] < t["No commitment"]).all()
    assert (t["3 years"] < t["1 year"]).all()


def test_azure_total_price_is_converted_to_hours():
    raw = pd.read_csv(BASE / "data" / "tables" / "azure_servers" / "azure_servers.csv")
    total = raw[(raw["place"] == "Spain") & (raw["machine"] == "Standard_D4s_v6") & (raw["term"] == "3 Years")]["price"].item()
    mine = spain[(spain["machine"] == "Standard_D4s_v6") & (spain["commitment"] == "3 years")]["usd_hour"].item()
    assert mine == pytest.approx(total / 3 / 365 / 24)


def test_bill_of_the_company_calculated_again():
    company = pd.read_csv(BASE / "data" / "tables" / "company" / "company.csv")
    p = spain[(spain["chip"] == "Intel") & (spain["commitment"] == "No commitment")]
    t = company.merge(p, on=["use_case", "vcpu"])
    start = (t["servers"] * 730 * t["usd_hour"]).groupby(t["cloud"]).sum()
    bill = result("07_company_bill").set_index("cloud")
    assert (bill["start_usd_month"] - start).abs().max() < 1


def test_no_cloud_always_wins_also_with_amd():
    for name in ["04_cheapest_cloud", "11_with_amd"]:
        t = result(name)
        if "use_case" in t:
            t = t[(t["use_case"] == "General") & (t["chip"] == "Intel")]
        best = t.loc[t.groupby("commitment")["usd_month"].idxmin()].set_index("commitment")["cloud"]
        assert best.to_dict() == {"No commitment": "Google", "1 year": "Google", "3 years": "Azure"}


def test_what_if_never_goes_down_when_less_is_used():
    t = result("08_what_if").sort_values(["cloud", "used_pct"])
    assert (t.groupby("cloud")["saving_pct"].diff().dropna() <= 0).all()


def history():
    spec = importlib.util.spec_from_file_location("history", BASE / "src" / "07_save_history.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_history_finds_the_changes_and_the_errors(tmp_path):
    h = history()
    now = prices[[*h.KEYS, "usd_hour"]].reset_index(drop=True)
    assert h.problems(now, now) == []

    later = now.copy()
    later.loc[0, "usd_hour"] *= 1.1
    now.to_csv(tmp_path / "2026-12.csv", index=False)
    later.to_csv(tmp_path / "2027-01.csv", index=False)
    c = h.changes(sorted(tmp_path.glob("*.csv")))
    assert len(c) == 1 and c["change_pct"].item() == 10 and c["month"].item() == "2027-01"

    later["usd_hour"] *= 5
    assert "strange" in h.problems(later, now)[0]
    assert "30" in h.problems(now[now["cloud"] != "Google"], None)[0]
