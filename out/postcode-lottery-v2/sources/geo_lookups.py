"""
geo_lookups.py - one row per English local authority district (LAD): its upper-tier
authority (county / unitary), its ITL3 area and its Integrated Care Board (April 2026).

Sources (all ONS Open Geography Portal, Open Government Licence):
  - LSOA (2021) to SICBL to ICB to Cancer Alliance to LAD (April 2026) lookup in England.
    ONS publishes no direct LAD -> ICB 2026 lookup, so LAD -> ICB26 is derived from LSOAs.
  - Ward to LAD to CTYUA to region to country (May 2026) lookup -> LAD -> upper tier.
  - LAD (April 2025) to LAU1 to ITL3 to ITL2 to ITL1 (January 2025) lookup -> ITL3 2025,
    the ITL edition used by ONS's regional GDP release (1998 to 2024, "ITL25").
  - ONS mid-2024 LSOA population estimates (broad age), to weight LADs that straddle ICBs.

Writes data/processed/geo_lookups/lad_lookup.csv (and lad_icb26_parts.csv, every LAD x ICB
piece with its population).

Run: /usr/bin/python3 -I out/postcode-lottery-v2/sources/geo_lookups.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / ".venv/lib/python3.9/site-packages")]

import json  # noqa: E402
from datetime import datetime, timezone  # noqa: E402

import openpyxl  # noqa: E402
import pandas as pd  # noqa: E402

from v2common import PROCESSED, RAW, download, get, heading, licence_lines, links, page_text, processed_dir  # noqa: E402

SOURCE = "geo_lookups"
SERVICES = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services"
ITEM = "https://www.arcgis.com/sharing/rest/content/items/{}?f=json"
HUB_CSV = "https://geoportal.statistics.gov.uk/api/download/v1/items/{}/csv?layers=0"
LICENCE_PAGE = "https://www.ons.gov.uk/methodology/geography/licences"
LOOKUPS = {   # file stem -> ArcGIS feature service name
    "lsoa21_sicbl26_icb26_cal26_lad26": "LSOA21_SICBL26_ICB26_CAL26_LAD26_EN_LU",
    "wd26_lad26_ctyua26_rgn26_ctry26": "WD26_LAD26_CTYUA26_RGN26_CTRY26_UK_LU",
    "lad25_lau125_itl325_itl225_itl125": "ITL125_ITL225_ITL325_LAU125_LAD25_UK_LU",
}
LSOA_POP_PAGE = ("https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/"
                 "populationestimates/datasets/lowersuperoutputareamidyearpopulationestimatesnationalstatistics")
LSOA_POP_SHEET = "Mid-2024 LSOA 2021"
OUT = processed_dir(SOURCE)


def ms_date(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d")


def fetch_lookup(stem, service):
    """Download one lookup as the portal's CSV, plus its item metadata (title, dates, licence)."""
    item_id = get(f"{SERVICES}/{service}/FeatureServer?f=json").json()["serviceItemId"]
    meta = get(ITEM.format(item_id)).json()
    published = ms_date(meta["created"])
    print(f"  {meta['title']}\n    item {item_id}, created {published}, modified {ms_date(meta['modified'])}"
          f"\n    licence info: {meta.get('licenseInfo')}")
    download(ITEM.format(item_id), SOURCE, f"{stem}_item.json", published, refresh=True)
    path = download(HUB_CSV.format(item_id), SOURCE, f"{stem}.csv", published,
                    note=f"{meta['title']} (ArcGIS item {item_id}; modified {ms_date(meta['modified'])})")
    return pd.read_csv(path, encoding="utf-8-sig", dtype=str)


def fetch_lsoa_population():
    text = page_text(LSOA_POP_PAGE)
    release = text.split("Release date:")[1].split("Next release")[0].strip()
    url = next(u for t, u in links(LSOA_POP_PAGE) if u.endswith("sapelsoabroadage20222024.xlsx"))
    path = download(url, SOURCE, "sapelsoabroadage20222024.xlsx", release)
    rows = list(openpyxl.load_workbook(path, read_only=True)[LSOA_POP_SHEET].iter_rows(values_only=True))
    header = next(i for i, r in enumerate(rows) if r and r[2] == "LSOA 2021 Code")
    df = pd.DataFrame(rows[header + 1:], columns=rows[header])
    return df[["LSOA 2021 Code", "Total"]].rename(columns={"LSOA 2021 Code": "LSOA21CD", "Total": "pop"}), release


def main():
    heading(f"FETCH: {SOURCE}")
    lic = licence_lines(LICENCE_PAGE, r"Lookup products are supplied under the Open Government Licence")
    if not lic:
        raise SystemExit("no open licence statement found for ONS lookups - stopping")

    lsoa = fetch_lookup("lsoa21_sicbl26_icb26_cal26_lad26", LOOKUPS["lsoa21_sicbl26_icb26_cal26_lad26"])
    ward = fetch_lookup("wd26_lad26_ctyua26_rgn26_ctry26", LOOKUPS["wd26_lad26_ctyua26_rgn26_ctry26"])
    itl = fetch_lookup("lad25_lau125_itl325_itl225_itl125", LOOKUPS["lad25_lau125_itl325_itl225_itl125"])
    pop, pop_release = fetch_lsoa_population()
    print(f"  LSOA populations: ONS mid-2024 estimates, released {pop_release}")

    # ---- LAD -> ICB26, weighted by LSOA population --------------------------------------
    lsoa = lsoa.merge(pop, on="LSOA21CD", how="left")
    missing_pop = lsoa["pop"].isna().sum()
    parts = (lsoa.groupby(["LAD26CD", "LAD26NM", "ICB26CD", "ICB26CDH", "ICB26NM"])
             .agg(lsoas=("LSOA21CD", "size"), population=("pop", "sum")).reset_index())
    parts["lad_population"] = parts.groupby("LAD26CD")["population"].transform("sum")
    parts["share"] = parts["population"] / parts["lad_population"]
    parts = parts.sort_values(["LAD26CD", "population"], ascending=[True, False])
    parts.to_csv(OUT / "lad_icb26_parts.csv", index=False)

    rows = []
    for lad, g in parts.groupby("LAD26CD", sort=True):
        main_part, others = g.iloc[0], g.iloc[1:]
        rows.append({
            "lad_code": lad, "lad_name": main_part["LAD26NM"],
            "icb26_code": main_part["ICB26CD"], "icb26_name": main_part["ICB26NM"],
            "icb26_ods_code": main_part["ICB26CDH"],
            "icb26_pop_share": round(main_part["share"], 4),
            "split": "; ".join(f"{r.ICB26CD} {r.ICB26NM} ({r.share:.1%} of mid-2024 pop, {r.lsoas} LSOAs)"
                               for r in others.itertuples()),
        })
    lad = pd.DataFrame(rows)

    # ---- LAD -> upper tier (CTYUA, May 2026) -------------------------------------------
    ut = ward[ward["LAD26CD"].str.startswith("E")][["LAD26CD", "LAD26NM", "CTYUA26CD", "CTYUA26NM"]].drop_duplicates()
    multi_ut = ut[ut.duplicated("LAD26CD", keep=False)]
    ut = ut.drop_duplicates("LAD26CD").rename(columns={"LAD26CD": "lad_code", "CTYUA26CD": "utla_code",
                                                        "CTYUA26NM": "utla_name"})

    # ---- LAD -> ITL3 (ITL 2025, LAD April 2025 codes) -----------------------------------
    it = itl[itl["LAD25CD"].str.startswith("E", na=False)][["LAD25CD", "LAD25NM", "ITL325CD", "ITL325NM"]].drop_duplicates()
    multi_itl = it[it.duplicated("LAD25CD", keep=False)]
    it = it.drop_duplicates("LAD25CD").rename(columns={"LAD25CD": "lad_code", "ITL325CD": "itl3_code",
                                                        "ITL325NM": "itl3_name"})

    out = (lad.merge(ut[["lad_code", "utla_code", "utla_name"]], on="lad_code", how="left")
              .merge(it[["lad_code", "itl3_code", "itl3_name"]], on="lad_code", how="left"))
    # The project's population file (mid-2025) still uses pre-April-2025 codes for some LADs
    # (Barnsley / Sheffield boundary change): record that file's code, matched on name.
    popfile = pd.read_csv(PROCESSED / "population" / "local_authority.csv", dtype={"area_code": str})
    england_lads = popfile[popfile["geography"].isin(["Unitary Authority", "Non-metropolitan District",
                                                       "Metropolitan District", "London Borough"])
                           & popfile["area_code"].str.startswith("E")]
    pop_codes = set(england_lads["area_code"])
    by_name = england_lads.groupby("area_name")["area_code"].agg(list).to_dict()
    out["population_file_code"] = [c if c in pop_codes else (by_name.get(n, [None])[0] if len(by_name.get(n, [])) == 1 else None)
                                   for c, n in zip(out["lad_code"], out["lad_name"])]
    cols = ["lad_code", "lad_name", "utla_code", "utla_name", "itl3_code", "itl3_name",
            "icb26_code", "icb26_name", "split", "icb26_pop_share", "icb26_ods_code", "population_file_code"]
    out = out[cols].sort_values("lad_code")
    out.to_csv(OUT / "lad_lookup.csv", index=False)

    # ---- Checks --------------------------------------------------------------------------
    heading(f"COVERAGE: {SOURCE}")
    print(f"  LSOAs in ICB26 lookup:        {len(lsoa):,}  (without a mid-2024 population: {missing_pop})")
    print(f"  LADs (LAD26) in output:       {len(out)}")
    print(f"  distinct ICB26 (any LSOA):    {lsoa['ICB26CD'].nunique()}")
    print(f"  distinct ICB26 (LAD primary): {out['icb26_code'].nunique()}")
    geo = json.loads((RAW / "icb_boundaries" / "icb_2026_bsc.geojson").read_text())
    geo_codes = {f["properties"]["ICB26CD"] for f in geo["features"]}
    lsoa_codes = set(lsoa["ICB26CD"])
    print(f"  ICB26 codes in boundaries:    {len(geo_codes)};  same set as lookup: {geo_codes == lsoa_codes}"
          + ("" if geo_codes == lsoa_codes else f"  only in boundaries {sorted(geo_codes - lsoa_codes)}, only in lookup {sorted(lsoa_codes - geo_codes)}"))
    no_primary = sorted(lsoa_codes - set(out["icb26_code"]))
    if no_primary:
        print(f"  ICBs that are no LAD's main ICB: {no_primary}")

    split = out[out["split"] != ""]
    print(f"\n  LADs straddling more than one ICB26: {len(split)}")
    for r in split.itertuples():
        print(f"    {r.lad_code} {r.lad_name}: main {r.icb26_code} {r.icb26_name} ({r.icb26_pop_share:.1%}); also {r.split}")

    print(f"\n  LADs with no upper tier match:  {out['utla_code'].isna().sum()}  {list(out.loc[out['utla_code'].isna(), 'lad_code'])}")
    print(f"  LADs with no ITL3 match:        {out['itl3_code'].isna().sum()}  {list(out.loc[out['itl3_code'].isna(), 'lad_code'])}")
    print(f"  LADs in >1 upper tier:          {multi_ut['LAD26CD'].nunique()}")
    print(f"  LADs in >1 ITL3:                {multi_itl['LAD25CD'].nunique()}")
    print(f"  distinct upper tiers: {out['utla_code'].nunique()}, distinct ITL3: {out['itl3_code'].nunique()}")

    # Code differences between editions
    lsoa_lads, ward_lads, itl_lads = set(out["lad_code"]), set(ut["lad_code"]), set(it["lad_code"])
    print("\n  LAD code differences between editions:")
    print(f"    LAD26 (ICB lookup) vs LAD26 (ward lookup): only ICB {sorted(lsoa_lads - ward_lads)}, only ward {sorted(ward_lads - lsoa_lads)}")
    print(f"    LAD26 (ICB lookup) vs LAD25 (ITL lookup):  only LAD26 {sorted(lsoa_lads - itl_lads)}, only LAD25 {sorted(itl_lads - lsoa_lads)}")

    print(f"    population/local_authority.csv England LADs: {len(pop_codes)}; matched {len(pop_codes & lsoa_lads)};"
          f" unmatched {sorted(pop_codes - lsoa_lads)}; in lookup but not population file {sorted(lsoa_lads - pop_codes)}")
    renamed = out[out["population_file_code"].notna() & (out["population_file_code"] != out["lad_code"])]
    for r in renamed.itertuples():
        print(f"    {r.lad_code} {r.lad_name} is {r.population_file_code} in the population file (matched by name)")
    print(f"    LADs matched to the population file by code or name: {out['population_file_code'].notna().sum()} of {len(out)}")
    print(f"\n  wrote {OUT / 'lad_lookup.csv'} ({len(out)} rows) and lad_icb26_parts.csv ({len(parts)} rows)")


if __name__ == "__main__":
    main()
