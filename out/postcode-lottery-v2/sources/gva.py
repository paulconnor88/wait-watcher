"""
gva.py - economic output by ITL3 area (England): GVA (balanced), current basic prices,
pounds million, with ONS's resident population and GVA per head.

Source: ONS "Regional gross domestic product: all ITL regions" dataset, which accompanies
the bulletin "Regional economic activity by gross domestic product, UK". Table 1 is GVA(B)
at current basic prices (GBP million); Table 6 is the resident population ONS uses for its
per head figures; Table 7 is GDP per head (ONS publishes no GVA per head in this file, so
gva_per_head_gbp is computed here as GVA / population).

The latest edition (1998 to 2024, released 23 September 2026) carries a notice: estimates
for ITL2 K5, K6, K7 (and areas in Wales and Scotland) are suppressed ("[u]") pending a fix.
So this script also reads the previous edition (1998 to 2023), which is complete, and writes
it separately - it does not substitute one for the other.

Writes data/processed/gva/itl3_gva.csv               (latest edition, latest year)
       data/processed/gva/itl3_gva_1998to2023_edition.csv (previous edition, its latest year)

Run: /usr/bin/python3 -I out/postcode-lottery-v2/sources/gva.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / ".venv/lib/python3.9/site-packages")]

import re  # noqa: E402

import openpyxl  # noqa: E402
import pandas as pd  # noqa: E402

from v2common import download, heading, licence_lines, links, page_text, processed_dir  # noqa: E402

SOURCE = "gva"
DATASET = ("https://www.ons.gov.uk/economy/grossdomesticproductgdp/datasets/"
           "regionalgrossdomesticproductallnutslevelregions")
BULLETIN = ("https://www.ons.gov.uk/economy/grossdomesticproductgdp/bulletins/"
            "regionaleconomicactivitybygrossdomesticproductuk/latest")
ENGLAND_ITL1 = ("TLC", "TLD", "TLE", "TLF", "TLG", "TLH", "TLI", "TLJ", "TLK")
OUT = processed_dir(SOURCE)


def table(wb, sheet):
    rows = list(wb[sheet].iter_rows(values_only=True))
    header = next(i for i, r in enumerate(rows) if r and r[0] == "ITL" and r[1] == "ITL code")
    df = pd.DataFrame(rows[header + 1:], columns=[str(c) for c in rows[header]])
    return df[df["ITL code"].notna()]


def published_line(wb):
    for sheet in ("Information",):
        for r in wb[sheet].iter_rows(values_only=True):
            if r[0] and "published on" in str(r[0]):
                return str(r[0])
    return ""


def num(v):
    """A number, or None for ONS markers such as "[u]" (suppressed) or "[z]" (not applicable)."""
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def build(path, label):
    wb = openpyxl.load_workbook(path, read_only=True)
    notice = []
    if "Notice" in wb.sheetnames:
        notice = [r[0] for r in wb["Notice"].iter_rows(values_only=True) if r[0] and r[0] != "Notice"]
    t1, t6, t7 = table(wb, "Table 1"), table(wb, "Table 6"), table(wb, "Table 7")
    year = [c for c in t1.columns if re.fullmatch(r"\d{4}", c)][-1]
    print(f"\n  [{label}] {published_line(wb)}  latest year: {year}")
    for n in notice:
        print(f"  [{label}] NOTICE in file: {n[:400]}{'...' if len(n) > 400 else ''}")

    def pick(t, level):
        t = t[(t["ITL"] == level)]
        return t[t["ITL code"].str.startswith(ENGLAND_ITL1)]

    gva, pop, gdph = pick(t1, "ITL3"), pick(t6, "ITL3"), pick(t7, "ITL3")
    df = pd.DataFrame({"itl3_code": gva["ITL code"].values, "itl3_name": gva["Region name"].values,
                       "year": int(year), "gva_raw": gva[year].values})
    df = df.merge(pop[["ITL code", year]].rename(columns={"ITL code": "itl3_code", year: "pop_raw"}), on="itl3_code", how="left")
    df = df.merge(gdph[["ITL code", year]].rename(columns={"ITL code": "itl3_code", year: "gdph_raw"}), on="itl3_code", how="left")
    df["gva_gbp_m"] = df["gva_raw"].map(num)
    df["population"] = df["pop_raw"].map(num)
    df["gva_per_head_gbp"] = (df["gva_gbp_m"] * 1e6 / df["population"]).round(0)
    df["gdp_per_head_gbp_published"] = df["gdph_raw"].map(num)
    df["status"] = df["gva_raw"].map(lambda v: "" if num(v) is not None else f"suppressed {v}")
    df["edition"] = label
    out = df[["itl3_code", "itl3_name", "year", "gva_gbp_m", "population", "gva_per_head_gbp",
              "gdp_per_head_gbp_published", "status", "edition"]]

    # ---- reconciliation --------------------------------------------------------------
    eng = t1[t1["ITL code"] == "TLB"]
    england_gva = num(eng[year].iloc[0])
    itl1 = pick(t1, "ITL1")
    itl1_sum = sum(num(v) for v in itl1[year])
    itl3_sum = out["gva_gbp_m"].sum(skipna=True)
    suppressed = out[out["status"] != ""]
    print(f"  [{label}] England ITL3 rows: {len(out)}  (suppressed: {len(suppressed)}"
          + (f": {', '.join(suppressed['itl3_code'])}" if len(suppressed) else "") + ")")
    print(f"  [{label}] England GVA {year} published (TLB 'England' row): GBP {england_gva:,.0f}m")
    print(f"  [{label}] sum of England ITL1 regions:                     GBP {itl1_sum:,.0f}m  (diff {itl1_sum - england_gva:+,.0f})")
    print(f"  [{label}] sum of England ITL3 areas (published values):    GBP {itl3_sum:,.0f}m  (diff {itl3_sum - england_gva:+,.0f})")
    if len(suppressed):
        sw = num(t1.loc[t1["ITL code"] == "TLK", year].iloc[0])
        sw_known = out.loc[out["itl3_code"].str.startswith("TLK"), "gva_gbp_m"].sum(skipna=True)
        print(f"  [{label}] gap = suppressed areas' combined GVA, implied by South West ITL1 (GBP {sw:,.0f}m)"
              f" minus its published ITL3s (GBP {sw_known:,.0f}m) = GBP {sw - sw_known:,.0f}m;"
              f" England gap = GBP {england_gva - itl3_sum:,.0f}m")
    eng_pop = num(t6.loc[t6["ITL code"] == "TLB", year].iloc[0])
    print(f"  [{label}] population: England {eng_pop:,.0f}; sum of ITL3 {out['population'].sum(skipna=True):,.0f}"
          f" (diff {out['population'].sum(skipna=True) - eng_pop:+,.0f}; missing for {out['population'].isna().sum()} areas)")
    return out, year


def main():
    heading(f"FETCH: {SOURCE}")
    text = page_text(DATASET)
    lic = licence_lines(DATASET, r"All content is available under the Open Government Licence v3\.0[^.]*", text=text, exact=True)
    release = re.search(r"Release date: (\d{1,2} \w+ \d{4})", text).group(1)
    print(f"  dataset page release date: {release}")
    btext = page_text(BULLETIN)
    print(f"  bulletin: {re.search(r'Release date: [^|]{0,60}?Next release: [A-Za-z ]+?(?= Table| Main)', btext).group(0)}")
    if not any(re.search(r"Open Government Licence v3", line) for line in lic):
        raise SystemExit("no Open Government Licence statement found - stopping")

    files = [u for _, u in links(DATASET) if re.search(r"/(\d{4})to(\d{4})/[^/]+\.xlsx$", u)]
    editions = sorted({(int(re.search(r"/\d{4}to(\d{4})/", u).group(1)), u) for u in files}, reverse=True)
    (latest_year, latest_url), (prev_year, prev_url) = editions[0], editions[1]
    latest = download(latest_url, SOURCE, f"regional_gdp_itl_1998to{latest_year}.xlsx", release)
    # The previous edition's own publication date is stated inside the file (read below).
    prev = download(prev_url, SOURCE, f"regional_gdp_itl_1998to{prev_year}.xlsx", "(read from file)")
    wb = openpyxl.load_workbook(prev, read_only=True)
    prev_pub = re.search(r"published on (\d{1,2} \w+ \d{4})", published_line(wb)).group(1)
    if "Correction" in wb.sheetnames:
        dates = [r[0].strftime("%d %B %Y") for r in wb["Correction"].iter_rows(values_only=True) if hasattr(r[0], "year")]
        prev_pub += f" (corrections {', '.join(dates)})"
    download(prev_url, SOURCE, f"regional_gdp_itl_1998to{prev_year}.xlsx", prev_pub)

    heading(f"COVERAGE / RECONCILIATION: {SOURCE}")
    out, year = build(latest, f"1998 to {latest_year} edition")
    out.to_csv(OUT / "itl3_gva.csv", index=False)
    out_prev, prev_latest = build(prev, f"1998 to {prev_year} edition")
    out_prev.to_csv(OUT / f"itl3_gva_1998to{prev_year}_edition.csv", index=False)
    print(f"\n  wrote {OUT / 'itl3_gva.csv'} ({len(out)} rows, year {year})")
    print(f"  wrote {OUT / f'itl3_gva_1998to{prev_year}_edition.csv'} ({len(out_prev)} rows, year {prev_latest})")

    lookup = Path(OUT.parent / "geo_lookups" / "lad_lookup.csv")
    if lookup.exists():
        codes = set(pd.read_csv(lookup)["itl3_code"])
        print(f"  ITL3 codes vs geo_lookups/lad_lookup.csv: {len(codes)} in lookup, {len(set(out['itl3_code']))} here;"
              f" only here {sorted(set(out['itl3_code']) - codes)}, only in lookup {sorted(codes - set(out['itl3_code']))}")


if __name__ == "__main__":
    main()
