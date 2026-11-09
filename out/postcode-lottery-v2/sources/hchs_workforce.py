"""
hchs_workforce.py - doctors in each NHS trust (and other core organisation): consultants and
all HCHS doctors, full time equivalent (FTE) and headcount, for the latest month published.

Source: NHS England "NHS Workforce Statistics" (monthly, Hospital and Community Health
Services, staff in NHS trusts and other core organisations).
  - CSV data files zip -> "Core 1. Staff group - England, NHSE region, ICS and org" gives FTE
    and headcount by organisation and staff group, including "HCHS doctors - All grades"
    and "HCHS doctors - Consultant". Its "National" rows are the England totals.
  - Data tables xlsx -> Table 1 (England, monthly) is the published England total we
    reconcile against, and the title sheet carries the licence statement.
  - Support organisations and central bodies data tables -> doctors who are not in trusts
    (they are outside the trust total, so are reported for context only).

Writes data/processed/hchs_workforce/doctors_by_org.csv

Run: /usr/bin/python3 -I out/postcode-lottery-v2/sources/hchs_workforce.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / ".venv/lib/python3.9/site-packages")]

import json  # noqa: E402
import re  # noqa: E402
import zipfile  # noqa: E402

import openpyxl  # noqa: E402
import pandas as pd  # noqa: E402

from v2common import PROCESSED, download, heading, licence_lines, links, page_text, processed_dir  # noqa: E402

SOURCE = "hchs_workforce"
INDEX = "https://digital.nhs.uk/data-and-information/publications/statistical/nhs-workforce-statistics"
TERMS = "https://digital.nhs.uk/about-nhs-digital/terms-and-conditions"
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december"]
ALL, CONS = "HCHS doctors - All grades", "HCHS doctors - Consultant"
OUT = processed_dir(SOURCE)


def latest_edition():
    """The newest edition page that actually has the trust CSV files (future editions are
    listed with no files)."""
    editions = []
    for _, url in links(INDEX):
        m = re.search(r"/nhs-workforce-statistics/([a-z]+)-(\d{4})$", url)
        if m and m.group(1) in MONTHS:
            editions.append(((int(m.group(2)), MONTHS.index(m.group(1)) + 1), url))
    for (year, month), url in sorted(set(editions), reverse=True):
        files = [(t, u) for t, u in links(url) if "files.digital.nhs.uk" in u]
        csv = [u for t, u in files if "Trusts and core organisations - CSV data files" in t]
        if csv:
            return (year, month), url, files
        print(f"  {url.rsplit('/', 1)[-1]}: no files yet (upcoming)")
    raise SystemExit("no edition with files found")


def table1_value(path, sheet, data_type, group, month_end):
    """Published England figure from Table 1 of a data tables workbook."""
    rows = list(openpyxl.load_workbook(path, read_only=True)[sheet].iter_rows(values_only=True))
    header = next(i for i, r in enumerate(rows) if r and r[0] == "Data type")
    col = next(j for j, v in enumerate(rows[header]) if hasattr(v, "year") and v.strftime("%Y-%m-%d") == month_end)
    row = next(r for r in rows[header + 1:] if r and r[0] == data_type and r[2] == group)
    return row[col]


def title_licence(path, sheet_names=("Title sheet", "Title Sheet")):
    wb = openpyxl.load_workbook(path, read_only=True)
    sheet = next(s for s in sheet_names if s in wb.sheetnames)
    lines = [str(r[0]) for r in wb[sheet].iter_rows(values_only=True) if r and r[0]]
    return [l for l in lines if re.search(r"licen[cs]e|Copyright|Publication date", l, re.I)]


def main():
    heading(f"FETCH: {SOURCE}")
    (year, month), page, files = latest_edition()
    text = page_text(page)
    pub = re.search(r"Publication Date: (\d{1,2} \w+ \d{4})", text).group(1)
    rng = re.search(r"Date Range: ([^A-Z]*\d{4} to [^A-Z]*\d{4})", text)
    print(f"  latest edition: {page}\n  publication date: {pub};  date range: {rng.group(1) if rng else '?'}")

    lic_page = licence_lines(page)                       # the publication page itself
    lic_terms = licence_lines(TERMS, r"released free-of-charge under the current version of the Open Government Licence")

    want = {"csv.zip": "Trusts and core organisations - CSV data files",
            "tables.xlsx": "Trusts and core organisations - data tables",
            "support_tables.xlsx": "Support organisations and central bodies - data tables"}
    paths = {}
    tag = f"{year}-{month:02d}"
    for key, label in want.items():
        url = next(u for t, u in files if label in t)
        paths[key] = download(url, SOURCE, f"hchs-{tag}-{key}", pub, note=label)

    print("\n  licence statement in the data tables workbook (title sheet):")
    file_lic = title_licence(paths["tables.xlsx"])
    for line in file_lic:
        print(f'    "{line}"')
    if not (lic_page or lic_terms or any("Open Government Licence" in l for l in file_lic)):
        raise SystemExit("no open licence statement found - stopping")

    # ---- Clean ---------------------------------------------------------------------------
    with zipfile.ZipFile(paths["csv.zip"]) as z:
        name = next(n for n in z.namelist() if n.startswith("Core 1. "))
        core1 = pd.read_csv(z.open(name), dtype={"ORG_CODE": str})
        name3 = next(n for n in z.namelist() if n.startswith("Core 3. "))
        core3 = pd.read_csv(z.open(name3), dtype={"ORG_CODE": str})
    month_end = core1["DATA_MONTH"].max()
    print(f"\n  {name}: latest month {month_end}")
    c = core1[core1["DATA_MONTH"] == month_end]
    orgs = c[c["DATA_LEVEL"] == "Organisation"]

    base = (orgs[orgs["STAFF_GROUP_1"] == "All staff groups"]
            .drop_duplicates("ORG_CODE")[["ORG_CODE", "ORG_NAME", "CLUSTER_GROUP", "BENCHMARK_GROUP",
                                          "ICS_CODE", "ICS_NAME", "NHSE_REGION_CODE", "NHSE_REGION_NAME"]])
    doc = orgs[orgs["STAFF_GROUP_1"].isin([ALL, CONS])]
    wide = doc.pivot_table(index="ORG_CODE", columns="STAFF_GROUP_1", values=["FTE", "HEADCOUNT"], aggfunc="sum")
    wide.columns = [f"{v}|{g}" for v, g in wide.columns]
    df = base.merge(wide.reset_index(), on="ORG_CODE", how="left").sort_values("ORG_CODE").reset_index(drop=True)
    no_doctors = df[f"FTE|{ALL}"].isna()
    no_cons = df[f"FTE|{CONS}"].isna()
    # The CSV has no row where an organisation has no staff in a group: that is zero.
    for col in [f"FTE|{ALL}", f"FTE|{CONS}", f"HEADCOUNT|{ALL}", f"HEADCOUNT|{CONS}"]:
        df[col] = df[col].fillna(0)
    out = pd.DataFrame({
        "org_code": df["ORG_CODE"], "org_name": df["ORG_NAME"], "month": month_end[:7],
        "consultants_fte": df[f"FTE|{CONS}"].round(5), "all_doctors_fte": df[f"FTE|{ALL}"].round(5),
        "consultants_headcount": df[f"HEADCOUNT|{CONS}"].astype(int),
        "all_doctors_headcount": df[f"HEADCOUNT|{ALL}"].astype(int),
        "org_type": df["CLUSTER_GROUP"], "benchmark_group": df["BENCHMARK_GROUP"],
        "ics_code": df["ICS_CODE"], "ics_name": df["ICS_NAME"],
        "nhse_region_code": df["NHSE_REGION_CODE"], "nhse_region_name": df["NHSE_REGION_NAME"],
    })
    out.to_csv(OUT / "doctors_by_org.csv", index=False)

    # ---- Reconciliation ------------------------------------------------------------------
    heading(f"COVERAGE / RECONCILIATION: {SOURCE}")
    print(f"  organisations: {len(out)}  ({out['org_type'].value_counts().to_dict()})")
    print(f"  with no HCHS doctors row (set to 0): {int(no_doctors.sum())}"
          + (f"  {[f'{a} {b} ({t})' for a, b, t in df.loc[no_doctors, ['ORG_CODE', 'ORG_NAME', 'CLUSTER_GROUP']].values]}" if no_doctors.any() else ""))
    print(f"  with doctors but no consultant row (set to 0): {int((no_cons & ~no_doctors).sum())}"
          f"  {sorted(df.loc[no_cons & ~no_doctors, 'CLUSTER_GROUP'].value_counts().to_dict().items())}")

    nat = c[c["DATA_LEVEL"] == "National"].set_index("STAFF_GROUP_1")
    print(f"\n  {'':34}{'sum of orgs':>14}{'CSV National':>14}{'Table 1 (xlsx)':>16}{'diff vs T1':>12}")
    for label, col, dtype, group in [("Consultants FTE", "consultants_fte", "FTE", CONS),
                                     ("All HCHS doctors FTE", "all_doctors_fte", "FTE", ALL),
                                     ("Consultants headcount", "consultants_headcount", "Headcount", CONS),
                                     ("All HCHS doctors headcount", "all_doctors_headcount", "Headcount", ALL)]:
        ours = out[col].sum()
        nat_v = nat.loc[group, "FTE" if dtype == "FTE" else "HEADCOUNT"]
        t1 = table1_value(paths["tables.xlsx"], "1", dtype, group, month_end)
        print(f"  {label:34}{ours:>14,.1f}{nat_v:>14,.1f}{t1:>16,.1f}{ours - t1:>+12,.1f}")
    print("  (Headcount: an England total counts each person once; a person working in two"
          " organisations counts in both, so the sum of organisations can exceed it.)")

    # cross-check consultants against the grade-and-specialty file (Core 3)
    c3 = core3[(core3["DATA_MONTH"] == month_end) & (core3["STAFF_GROUP_1"] == CONS)]
    c3_sum = c3.groupby("ORG_CODE")["FTE"].sum()
    merged = out.set_index("org_code")["consultants_fte"].to_frame().join(c3_sum.rename("core3"), how="outer").fillna(0)
    worst = (merged["consultants_fte"] - merged["core3"]).abs()
    print(f"\n  Core 3 (grade x specialty, org) consultant FTE sum: {c3_sum.sum():,.1f};"
          f" largest per-org difference vs Core 1: {worst.max():.5f} ({worst.idxmax()})")

    rows = list(openpyxl.load_workbook(paths["support_tables.xlsx"], read_only=True)["1"].iter_rows(values_only=True))
    header = next(i for i, r in enumerate(rows) if r and r[0] == "Data type")
    col = next(j for j, v in enumerate(rows[header]) if hasattr(v, "year") and v.strftime("%Y-%m-%d") == month_end)
    sup = {(r[0], r[2]): r[col] for r in rows[header + 1:] if r and r[0] in ("FTE", "Headcount")}
    print(f"  Not in the trust figures - support organisations and central bodies, {month_end}:"
          f" {sup[('FTE', ALL)]:,.1f} FTE doctors ({sup[('FTE', CONS)]:,.1f} consultants);"
          f" headcount {sup[('Headcount', ALL)]:,} ({sup[('Headcount', CONS)]:,})")

    # organisations that disappeared in the last 12 months, and where their staff went
    tot = core1[(core1["DATA_LEVEL"] == "Organisation") & (core1["STAFF_GROUP_1"] == "All staff groups")
                & (core1["MAIN_STAFF_GROUP"] == "All staff groups")]
    w = tot.pivot_table(index="ORG_CODE", columns="DATA_MONTH", values="FTE")
    names = tot.drop_duplicates("ORG_CODE", keep="last").set_index("ORG_CODE")["ORG_NAME"]
    months = list(w.columns)
    year_ago = months[-13]
    gone = sorted(set(w.index[w[year_ago].notna()]) - set(w.index[w[month_end].notna()]))
    new_orgs = sorted(set(w.index[w[month_end].notna()]) - set(w.index[w[year_ago].notna()]))
    print(f"\n  organisations in {year_ago} but not {month_end}: {len(gone)}")
    for code in gone:
        last = w.loc[code].last_valid_index()
        nxt = months[months.index(last) + 1]
        size = w.loc[code, last]
        icbs = set(tot.loc[tot["CLUSTER_GROUP"] == "Integrated Care Board", "ORG_CODE"])
        change = (w[nxt].fillna(0) - w[last].fillna(0)).drop([code] + sorted(icbs & set(w.index)), errors="ignore")
        close = change[(change > 0.75 * size) & (change < 1.25 * size)]
        if code.startswith("Q") or close.empty:
            successor = "no single organisation gained a similar FTE" if not code.startswith("Q") else "ICB (2026 ICB mergers)"
        else:
            best = (close - size).abs().idxmin()
            successor = f"FTE moved to {best} {names[best]} (+{change[best]:,.0f} in {nxt})"
        print(f"    {code} {names[code]}: last month {last} ({size:,.0f} FTE); {successor}")
    print(f"  organisations new since {year_ago}: {[f'{c} {names[c]}' for c in new_orgs]}")
    print("  (organisation names in the CSV are current names, e.g. RA7 appears as its latest name throughout)")

    # match to the waiting-list providers (RTT)
    lookup = PROCESSED / "rtt" / "lookup.json"
    if lookup.exists():
        rtt = json.loads(lookup.read_text())["providers"]
        rtt_trusts = {k for k in rtt if re.fullmatch(r"R[A-Z0-9]{2}", k)}
        ours = set(out["org_code"])
        trusts = set(out.loc[out["org_type"] != "Integrated Care Board", "org_code"])
        print(f"\n  RTT provider codes that look like NHS trusts (R + 2): {len(rtt_trusts)};"
              f" in this file: {len(rtt_trusts & ours)}; missing: "
              + ", ".join(f"{c} (last in workforce data {w.loc[c].last_valid_index()[:7] if c in w.index else 'never'})"
                          for c in sorted(rtt_trusts - ours)))
        print(f"  trusts here not in RTT: {len(trusts - set(rtt))}  e.g. "
              + ", ".join(f"{c} ({out.loc[out.org_code == c, 'org_type'].iloc[0]})" for c in sorted(trusts - set(rtt))[:12]))
    print(f"\n  wrote {OUT / 'doctors_by_org.csv'} ({len(out)} rows, month {month_end[:7]})")


if __name__ == "__main__":
    main()
