"""The whole wait: band counts for each stage of the journey, by where patients live.

Run from the project folder, after kitchen/reconcile.py passes:
    python -W ignore out/the-whole-wait/compute.py
(On this laptop the .venv interpreter link is broken, so it was run with /usr/bin/python3 and the .venv's
site-packages on the path; the script adds that path itself.)

Reads raw files only, and writes to out/the-whole-wait/data/:
  rtt_area.csv        month x today's area x part (still waiting, treated with an operation, treated in clinic,
                      new clock starts): weekly-band counts, all departments (the C_999 rows), NONC left out.
                      An extra area "_ENGLAND" holds England on the commissioner basis (all rows minus NONC).
  rtt_provider_area.csv  month x provider x area: still waiting and new clock starts (the keys used to map
                      provider-level e-RS and DM01 figures to areas)
  dm01_area.csv       month x today's area: DM01 weekly-band counts (the TOTAL test rows), by the
                      commissioner on each row, NONC left out; plus "_ENGLAND" (all rows minus NONC)
  dm01_provider.csv   month x provider: DM01 weekly-band counts (all rows), for the provider-mix mapping
  gp_area.csv         month x area x staff group: booking-to-appointment band counts. Staff groups: "all" (every
                      appointment), "gp" (HCP_TYPE GP), "gp_consult" (GP, national category General Consultation
                      Routine or Acute). Area = the practice's ICB in August 2026 (kitchen practice_month.csv),
                      falling back to its sub-ICB location mapped to today's area.
  gp_practice_aug26.csv  practice x staff group bands, August 2026 (for the spot check and the flags sensitivity)
"""
import json
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / ".venv/lib/python3.9/site-packages"))
sys.path.insert(0, str(PROJECT / "kitchen" / "sources"))
sys.path.insert(0, str(PROJECT / "kitchen"))

import pandas as pd  # noqa: E402
from rtt import band_upper_weeks, raw_csv_for, today_icb  # noqa: E402

OUT = HERE / "data"
RAW = PROJECT / "data" / "raw"
RTT_MONTHS = ["2025-06", "2025-07", "2025-08", "2026-03", "2026-06", "2026-07", "2026-08"]
# Keys for every month read: the latest month, plus the base months NHS England used for trusts that sent nothing
# (missing_trusts.json: RHQ 2025-06, RA9 2026-03, RK9 2026-06, RNS 2026-07), so their e-RS and DM01 figures can be
# shared out to areas too.
KEY_MONTHS = set(RTT_MONTHS)
PARTS = {"Incomplete Pathways": "waiting", "Completed Pathways For Admitted Patients": "admitted",
         "Completed Pathways For Non-Admitted Patients": "nonadmitted", "New RTT Periods - All Patients": "new"}
DM01_FILES = {"2025-08": "DM01-AUGUST-2025-full-extract_M0N7G.zip", "2026-07": "DM01-JULY-2026-full-extract_5WSGC.zip",
              "2026-08": "DM01-AUGUST-2026-full-extract_FT0CD.zip"}
DM01_BANDS = ["00 < 01 Week", "01 < 02 Weeks", "02 < 03 Weeks", "03 < 04 Weeks", "04 < 05 Weeks", "05 < 06 Weeks",
              "06 < 07 Weeks", "07 < 08 Weeks", "08 < 09 Weeks", "09 < 10 Weeks", "10 < 11 Weeks", "11 < 12 Weeks",
              "12 < 13 Weeks", "13+ Weeks"]
GP_FILES = {"2025-08": ("Practice_Level_Crosstab_Oct_25.zip", "Practice_Level_Crosstab_Aug_25.csv"),
            "2026-08": ("Practice_Level_Crosstab_Aug_26.zip", "Practice_Level_Crosstab_Aug_26.csv")}
GP_BANDS = {"Same Day": "same_day", "1 Day": "day_1", "2 to 7 Days": "days_2_7", "8  to 14 Days": "days_8_14",
            "15  to 21 Days": "days_15_21", "22  to 28 Days": "days_22_28", "More than 28 Days": "over_28",
            "Unknown / Data Issue": "unknown"}
GP_CONSULT = {"General Consultation Routine", "General Consultation Acute"}


def rtt(mapping):
    area_rows, key_rows = [], []
    for month in RTT_MONTHS:
        path = raw_csv_for(month)
        print("  RTT", path.name)
        t = pd.read_csv(path, low_memory=False)
        upper = band_upper_weeks(t.columns)
        bands = list(upper)
        t[bands] = t[bands].fillna(0)
        t = t[(t["Treatment Function Code"] == "C_999") & t["RTT Part Description"].isin(PARTS)].copy()
        t["part"] = t["RTT Part Description"].map(PARTS)
        # New clock starts have no weekly bands; their count is in "Total All".
        t["count"] = t["Total All"].fillna(0)
        t = t[t["Commissioner Org Code"] != "NONC"]
        t["area"] = today_icb(t, mapping)
        g = t.groupby(["area", "part"], as_index=False)[bands + ["count"]].sum()
        e = t.groupby("part", as_index=False)[bands + ["count"]].sum().assign(area="_ENGLAND")
        area_rows.append(pd.concat([g, e]).assign(month=month))
        if month in KEY_MONTHS:
            k = t[t.part.isin(["waiting", "new"])].groupby(["Provider Org Code", "area", "part"])["count"].sum().unstack(fill_value=0)
            key_rows.append(k.reset_index().rename(columns={"Provider Org Code": "provider"}).assign(month=month))
    pd.concat(area_rows).to_csv(OUT / "rtt_area.csv", index=False)
    pd.concat(key_rows).to_csv(OUT / "rtt_provider_area.csv", index=False)


def dm01(mapping):
    area_rows, prov_rows = [], []
    for month, name in DM01_FILES.items():
        print("  DM01", name)
        with zipfile.ZipFile(RAW / "dm01" / name) as z:
            inner = [n for n in z.namelist() if n.endswith(".csv")][0]
            with z.open(inner) as f:
                t = pd.read_csv(f, low_memory=False)
        t = t[t["Diagnostic Tests"] == "TOTAL"].copy()
        t[DM01_BANDS + ["Total WL"]] = t[DM01_BANDS + ["Total WL"]].fillna(0)
        prov_rows.append(t.groupby("Provider Org Code", as_index=False)[DM01_BANDS + ["Total WL"]].sum().assign(month=month))
        t = t[t["Commissioner Org Code"] != "NONC"]
        t["area"] = today_icb(t, mapping)
        g = t.groupby("area", as_index=False)[DM01_BANDS + ["Total WL"]].sum()
        e = pd.DataFrame([t[DM01_BANDS + ["Total WL"]].sum()]).assign(area="_ENGLAND")
        area_rows.append(pd.concat([g, e]).assign(month=month))
    pd.concat(area_rows).to_csv(OUT / "dm01_area.csv", index=False)
    pd.concat(prov_rows).to_csv(OUT / "dm01_provider.csv", index=False)


def gp(mapping):
    pm = pd.read_csv(PROJECT / "data/processed/gpad/practice_month.csv", usecols=["month", "practice_code", "icb_code"])
    icb = pd.read_csv(PROJECT / "data/processed/gpad/icb_month.csv", usecols=["month", "icb_code", "icb_name"])
    names = dict(icb[icb.month == "2026-08"][["icb_code", "icb_name"]].values)
    practice_area = {p: names[c].upper() for p, c in pm[pm.month == "2026-08"][["practice_code", "icb_code"]].values}
    sub_icb = mapping["by_commissioner_code"]
    rows = []
    for month, (zname, inner) in GP_FILES.items():
        print("  GP", zname, inner)
        with zipfile.ZipFile(RAW / "gpad" / zname) as z, z.open(inner) as f:
            t = pd.read_csv(f, usecols=["GP_CODE", "SUB_ICB_LOCATION_CODE", "HCP_TYPE", "NATIONAL_CATEGORY",
                                        "TIME_BETWEEN_BOOK_AND_APPT", "COUNT_OF_APPOINTMENTS"])
        unknown_band = set(t.TIME_BETWEEN_BOOK_AND_APPT.unique()) - set(GP_BANDS)
        if unknown_band:
            raise SystemExit(f"unexpected booking-time bands: {unknown_band}")
        t["band"] = t.TIME_BETWEEN_BOOK_AND_APPT.map(GP_BANDS)
        t["area"] = t.GP_CODE.map(practice_area).fillna(t.SUB_ICB_LOCATION_CODE.map(sub_icb)).fillna("Unknown")
        t["is_gp"] = t.HCP_TYPE == "GP"
        t["is_consult"] = t.is_gp & t.NATIONAL_CATEGORY.isin(GP_CONSULT)
        parts = []
        for group, mask in (("all", slice(None)), ("gp", t.is_gp), ("gp_consult", t.is_consult)):
            s = t.loc[mask] if group != "all" else t
            parts.append(s.groupby(["GP_CODE", "area", "band"])["COUNT_OF_APPOINTMENTS"].sum()
                         .unstack(fill_value=0).reset_index().assign(group=group))
        prac = pd.concat(parts).fillna(0)
        for c in GP_BANDS.values():
            if c not in prac:
                prac[c] = 0
        if month == "2026-08":
            prac.to_csv(OUT / "gp_practice_aug26.csv", index=False)
        a = prac.groupby(["area", "group"], as_index=False)[list(GP_BANDS.values())].sum()
        e = prac.groupby("group", as_index=False)[list(GP_BANDS.values())].sum().assign(area="_ENGLAND")
        a["practices"] = a.merge(prac.groupby(["area", "group"]).GP_CODE.nunique().rename("n").reset_index(),
                                 on=["area", "group"], how="left")["n"].values
        rows.append(pd.concat([a, e]).assign(month=month))
    pd.concat(rows).to_csv(OUT / "gp_area.csv", index=False)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mapping = json.loads((PROJECT / "data/processed/rtt/icb_mapping.json").read_text())
    rtt(mapping)
    dm01(mapping)
    gp(mapping)
    print("done")


if __name__ == "__main__":
    main()
