"""The whole wait: checks on the stage figures. Writes out/the-whole-wait/checks.json.

1. GP-only England total against NHS England's National Overview (HCP_TYPE GP, August 2026).
2. DM01: providers with 1,000+ waiting in July 2026 that sent nothing in August 2026.
3. Lincolnshire tests (53% over 6 weeks): by provider and by test, August 2026, and the last 12 months.
4. GP flags: area same-day shares with and without practices on the kitchen's "check before using" list.
5. Areas in the slowest third on three or more stages, and what independence would predict.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / ".venv/lib/python3.9/site-packages"))
import pandas as pd  # noqa: E402

D = HERE / "data"
out = {}

# 1
nat = pd.read_csv(PROJECT / "data/raw/published/gpad-national-overview-2026-08.csv")
nat_gp = int(nat[(nat.APPOINTMENT_MONTH == "AUG2026") & (nat.HCP_TYPE == "GP")].APPOINTMENTS.sum())
g = pd.read_csv(D / "gp_area.csv")
e = g[(g.month == "2026-08") & (g.area == "_ENGLAND") & (g.group == "gp")].iloc[0]
ours = int(sum(e[c] for c in ["same_day", "day_1", "days_2_7", "days_8_14", "days_15_21", "days_22_28", "over_28", "unknown"]))
out["gp_only_england_aug26"] = {"ours_practice_level": ours, "published_national_overview": nat_gp, "difference": ours - nat_gp}
e_all = g[(g.month == "2026-08") & (g.area == "_ENGLAND") & (g.group == "all")].iloc[0]
out["gp_all_england_aug26"] = int(sum(e_all[c] for c in ["same_day", "day_1", "days_2_7", "days_8_14", "days_15_21",
                                                        "days_22_28", "over_28", "unknown"]))
out["gp_unknown_area_rows"] = int(g[(g.month == "2026-08") & (g.area == "Unknown")].drop(columns=["area", "group", "month"]).sum().sum()) \
    if (g.area == "Unknown").any() else 0

# 2
dp = pd.read_csv(D / "dm01_provider.csv")
jul = dp[dp.month == "2026-07"].set_index("Provider Org Code")["Total WL"]
aug = dp[dp.month == "2026-08"].set_index("Provider Org Code")["Total WL"]
gone = jul[(jul >= 1000) & (aug.reindex(jul.index).fillna(0) == 0)]
out["dm01_missing_aug26"] = {k: int(v) for k, v in gone.items()}
out["dm01_missing_share_of_england_pct"] = round(gone.sum() / jul.sum() * 100, 2)

# 3
dm = pd.read_csv(PROJECT / "data/processed/dm01/dm01.csv")
lin = {"RWD": "United Lincolnshire Teaching Hospitals"}
r = dm[dm.provider_code == "RWD"]
tot = r.groupby("month")[["total_waiting"]].sum()
six = r.assign(six=r.total_waiting * r.pct_6_weeks_plus / 100).groupby("month").six.sum()
out["lincolnshire_RWD_pct_6_plus_by_month"] = {m: round(six[m] / tot.loc[m, "total_waiting"] * 100, 1)
                                               for m in tot.index if m >= "2025-08"}
latest = r[r.month == "2026-08"].sort_values("total_waiting", ascending=False)
out["lincolnshire_RWD_by_test_aug26"] = [{"test": t.test, "waiting": int(t.total_waiting), "pct_6_plus": t.pct_6_weeks_plus}
                                         for t in latest.itertuples() if t.total_waiting >= 500]

# 4
flags = json.loads((PROJECT / "data/processed/gpad/check_before_using.json").read_text())
recent = {p for p, why in flags.items() if why.endswith("(to 2026-08)") or why.endswith("(to 2026-07)")}
pr = pd.read_csv(D / "gp_practice_aug26.csv")
pr = pr[(pr.group == "gp") & (pr.area != "Unknown")]
bands = ["same_day", "day_1", "days_2_7", "days_8_14", "days_15_21", "days_22_28", "over_28"]


def same_day(t):
    a = t.groupby("area")[bands].sum()
    return a.same_day / a.sum(axis=1) * 100


base, noflag = same_day(pr), same_day(pr[~pr.GP_CODE.isin(recent)])
diff = (noflag - base).abs()
out["gp_flags"] = {"practices_flagged_jul_aug_2026": len(recent), "max_area_change_pts": round(diff.max(), 2),
                   "area_with_max_change": diff.idxmax(), "rank_corr": round(base.rank().corr(noflag.rank()), 3)}

# 5
a = pd.read_csv(D / "areas.csv")
st = {"gp": "rank_gp", "referral": "rank_referral", "hospital": "rank_hospital", "tests": "rank_tests"}
n = {k: a[v].notna().sum() for k, v in st.items()}
slow = pd.DataFrame({k: (a[v] - 1) / (n[k] - 1) >= 2 / 3 for k, v in st.items()})
slow[a[list(st.values())].isna().values] = False
avail = a[list(st.values())].notna().sum(axis=1)
a["slow_count"] = slow.sum(axis=1)
four = a[avail == 4]
out["slow_three_plus"] = [{"area": r.area, "slow_stages": [k for k in st if slow.loc[i, k]], "stages_measured": int(avail[i])}
                          for i, r in a.iterrows() if r.slow_count >= 3 or (avail[i] == 3 and r.slow_count == 3)]
# Expected counts if stages were unrelated, using each stage's actual share of these areas in its slowest third
# (Poisson-binomial), and also the simple 1/3 version.
shares = [slow.loc[four.index, k].mean() for k in st]
dist = [1.0]
for q in shares:
    dist = [(dist[i] if i < len(dist) else 0) * (1 - q) + (dist[i - 1] * q if i >= 1 else 0) for i in range(len(dist) + 1)]
exp = {k: round(len(four) * dist[k], 1) for k in range(5)}
exp_third = {k: round(len(four) * math.comb(4, k) * (1 / 3) ** k * (2 / 3) ** (4 - k), 1) for k in range(5)}
out["slowest_third_counts"] = {"observed": {int(k): int(v) for k, v in four.slow_count.value_counts().sort_index().items()},
                               "expected_if_independent": exp,
                               "expected_if_independent_one_third_each": exp_third,
                               "stage_shares_in_slowest_third": [round(q, 3) for q in shares],
                               "areas_with_all_four": int(len(four))}

(HERE / "checks.json").write_text(json.dumps(out, indent=1, default=str))
print(json.dumps(out, indent=1, default=str))
