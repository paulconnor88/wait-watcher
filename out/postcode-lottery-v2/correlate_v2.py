"""Postcode lottery v2, section 4: what goes with long waits? Correlations as pictures, never causes.

Run from the project folder, after analyse_v2.py and the three fetch scripts in sources/:
    PYTHONPATH=.venv/lib/python3.9/site-packages /usr/bin/python3 -W ignore out/postcode-lottery-v2/correlate_v2.py
Reads facts_core.json and writes facts.json (core + section 4) and data/area_variables.csv.

Outcomes, per area, all departments combined, August 2026 (from analyse_v2.section2, same rules):
  share of waits under 18 weeks; share of waits over 52 weeks.
Variables, per area (today's 36 ICBs), each built in its own function below:
  deprivation             IMD 2025 average score (Fingertips, upper-tier council), population-weighted to ICBs
  healthy life expectancy at birth, mean of women's and men's (Fingertips, council), population-weighted
  population, share 65+   ONS mid-2025 council estimates, councils mapped to 2026 ICBs (ONS lookup)
  waits per 1,000 people  August 2026 waits (commissioner basis) / mid-2025 population
  GVA per head            ONS regional GVA (balanced) per head by ITL3, given to each council, population-weighted
  NHS acute trusts        acute and specialist NHS trusts holding 5%+ of the area's waits (commissioner mix)
  consultants / doctors   per 100,000 people: each acute or specialist trust's FTE (NHS England Digital HCHS workforce
                          statistics) shared out to areas in proportion to where its RTT waits live
  independent share       share of the area's waits held by independent-sector providers
  population density      people per km2 (ONS 2026 boundaries, clipped to the coast)
  distance to hospital    straight-line km from each GP practice to the nearest NHS acute hospital site, middle value
                          across the area's practices, practices weighted by GP appointments (August 2026)
Spearman's rho with a permutation p-value (20,000 shuffles), n stated.
Rule, fixed before looking: a variable "earns a mention" if |rho| >= 0.35 and p < 0.05 on at least one outcome.
Below that it's "too weak to mention". With 24 tests, about one would pass p < 0.05 by chance, so each also says whether
it survives a Bonferroni cut (p < 0.05 / 24). Every output carries: 36 areas (fewer where data are missing), one month,
association not cause.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "postcode-lottery"))
import analyse as A  # noqa: E402
from analyse_v2 import E54, spearman  # noqa: E402

PROJECT = A.PROJECT
P = PROJECT / "data/processed"
SCRIPT = "correlate_v2.py"
LAD_GEOS = {"Unitary Authority", "Non-metropolitan District", "Metropolitan District", "London Borough"}
CODE_TO_NAME = {c: n for n, c in E54.items()}
CAVEAT = "36 areas (fewer where hospitals sent no figures), one month (August 2026); association, not cause."


def lad_table():
    """Every English council (district level) with its 2026 ICB, upper-tier council, ITL3 and mid-2025 population."""
    lk = pd.read_csv(P / "geo_lookups/lad_lookup.csv", dtype=str)
    pop = pd.read_csv(P / "population/local_authority.csv")
    pop = pop[pop.geography.isin(LAD_GEOS)][["area_code", "population", "aged_65_plus"]]
    t = pop.merge(lk, left_on="area_code", right_on="lad_code", how="left")
    missing = t[t.icb26_code.isna()]
    if len(missing):
        raise SystemExit(f"{len(missing)} councils have no 2026 ICB: {missing.area_code.tolist()[:10]}")
    return t


def population(t):
    g = t.groupby("icb26_code")[["population", "aged_65_plus"]].sum()
    g["pct_65_plus"] = g.aged_65_plus / g.population * 100
    return g


def fingertips(t):
    """IMD and healthy life expectancy: each council gets its upper-tier council's value, weighted by population."""
    f = pd.read_csv(P / "fingertips/local_authority.csv")
    f["hle_birth"] = f[["healthy_life_expectancy_birth_female", "healthy_life_expectancy_birth_male"]].mean(axis=1)
    f = f.set_index("area_code")
    out, unmatched = {}, set()
    for col in ("deprivation_score_imd2025", "hle_birth"):
        v = t.utla_code.map(f[col])
        v = v.fillna(t.lad_code.map(f[col]))            # unitary councils: the district is the upper tier
        unmatched |= set(t.loc[v.isna(), "utla_code"])
        w = t.population.where(v.notna())
        out[col] = (v * w).groupby(t.icb26_code).sum() / w.groupby(t.icb26_code).sum()
    return pd.DataFrame(out), sorted(x for x in unmatched if isinstance(x, str))


def gva(t):
    g = pd.read_csv(P / "gva/itl3_gva.csv", dtype={"itl3_code": str}).set_index("itl3_code")
    v = t.itl3_code.map(g.gva_per_head_gbp)
    unmatched = sorted(set(t.loc[v.isna(), "itl3_code"].dropna()))
    w = t.population.where(v.notna())
    s = (v * w).groupby(t.icb26_code).sum() / w.groupby(t.icb26_code).sum()
    return s.rename("gva_per_head_gbp"), unmatched, int(g.year.iloc[0])


def provider_mix():
    """From the provider x area split: acute trusts serving, independent share, and each trust's area shares."""
    pa = pd.read_csv(HERE / "data/provider_area_waits.csv")
    pa = pa[(pa.month == "2026-08") & (pa["Treatment Function Code"] == "C_999")]
    types = json.loads((P / "rtt/lookup.json").read_text())["provider_types"]
    pa["type"] = pa["Provider Org Code"].map(types).fillna("unknown")
    in_area = pa[pa.area.isin(E54)]
    area_tot = in_area.groupby("area").waits.sum()
    share = in_area.assign(s=in_area.waits / in_area.area.map(area_tot))
    nhs = share[share["Provider Org Code"].str.startswith("R") & share.type.isin(["acute", "specialist"])]
    trusts5 = nhs[nhs.s >= 0.05].groupby("area").size()
    indep = share[share.type == "independent"].groupby("area").waits.sum() / area_tot * 100
    largest = share.groupby("area").s.max() * 100
    # each trust's waits by area, over ALL its waits (NONC, Welsh and no-area rows included in the denominator, so
    # the share of its doctors that serves those patients isn't given to an English area)
    raw = pd.read_csv(HERE / "data/provider_area_waits.csv")
    raw = raw[(raw.month == "2026-08") & (raw["Treatment Function Code"] == "C_999")]
    return trusts5, indep, largest, raw, types


def doctors(raw, types, pop):
    d = pd.read_csv(P / "hchs_workforce/doctors_by_org.csv")
    trust_tot = raw.groupby("Provider Org Code").waits.sum()
    allc = raw[raw.area.isin(E54)].copy()
    allc["s"] = allc.waits / allc["Provider Org Code"].map(trust_tot)
    keep = [c for c, ty in types.items() if ty in ("acute", "specialist") and c.startswith("R")]
    d = d[d.org_code.isin(keep)].set_index("org_code")
    allc = allc[allc["Provider Org Code"].isin(d.index)]
    out = {}
    for col in ("consultants_fte", "all_doctors_fte"):
        alloc = allc.s * allc["Provider Org Code"].map(d[col])
        out[col] = alloc.groupby(allc.area.map(E54)).sum()
    no_rtt = sorted(set(d.index) - set(raw["Provider Org Code"]))
    unmatched = sorted(set(keep) & set(raw["Provider Org Code"]) - set(d.index))
    df = pd.DataFrame(out)
    df["consultants_per_100k"] = df.consultants_fte / pop.population * 1e5
    df["doctors_per_100k"] = df.all_doctors_fte / pop.population * 1e5
    total_fte = float(d.loc[d.index.isin(allc["Provider Org Code"]), "consultants_fte"].sum())
    return df, {"trusts_used": int(allc["Provider Org Code"].nunique()), "trusts_without_rtt_waits": no_rtt,
                "rtt_trusts_without_workforce_row": unmatched,
                "consultant_fte_of_trusts_used": round(total_fte, 1),
                "consultant_fte_given_to_english_areas": round(float(df.consultants_fte.sum()), 1),
                "month": str(pd.read_csv(P / "hchs_workforce/doctors_by_org.csv").month.iloc[0])}


def density(pop):
    geo = json.loads((PROJECT / "data/raw/icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]

    def ring_area(r):
        x, y = np.array(r).T
        return 0.5 * (np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))

    km2 = {}
    for f in geo:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        km2[f["properties"]["ICB26CD"]] = sum(abs(ring_area(p[0])) - sum(abs(ring_area(h)) for h in p[1:]) for p in polys) / 1e6
    s = pd.Series(km2)
    return (pop.population / s).rename("people_per_km2"), s


def hav(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371.0 * 2 * np.arcsin(np.sqrt(a))


def distance(types):
    loc = json.loads((P / "ods/locations.json").read_text())
    sites = [(s["latitude"], s["longitude"]) for c, v in loc.items() if types.get(c) == "acute" and c.startswith("R")
             for s in v["sites"] if s["treatment"] and s["latitude"] is not None]
    sl = np.array(sites)
    p = pd.read_csv(P / "gp_practices/practices.csv")
    p = p[(p.status == "ACTIVE") & p.latitude.notna()].copy()
    m = json.loads((P / "rtt/icb_mapping.json").read_text())["by_commissioner_code"]
    p["area"] = p.sub_icb_code.map(m)
    p = p[p.area.isin(E54)]
    gp = pd.read_csv(P / "gpad/practice_month.csv", usecols=["month", "practice_code", "appointments"])
    w = gp[gp.month == gp.month.max()].set_index("practice_code").appointments
    p["w"] = p.practice_code.map(w).fillna(0)
    p["km"] = [hav(la, lo, sl[:, 0], sl[:, 1]).min() for la, lo in zip(p.latitude, p.longitude)]

    def wmedian(g):
        g = g[g.w > 0].sort_values("km")
        c = g.w.cumsum()
        return float(g.km[c >= c.iloc[-1] / 2].iloc[0]) if len(g) else np.nan

    s = p.groupby(p.area.map(E54)).apply(wmedian)
    return s.rename("km_to_acute_hospital"), {"acute_sites": len(sites), "practices": int(len(p)),
                                              "practices_weighted": int((p.w > 0).sum()), "weights_month": str(gp.month.max())}


VARIABLES = [  # column, plain label, unit, source line
    ("deprivation_score_imd2025", "Deprivation", "IMD 2025 average score (higher = more deprived)",
     "OHID Fingertips (MHCLG English Indices of Deprivation 2025), OGL v3.0"),
    ("hle_birth", "Healthy life expectancy", "years, at birth (women's and men's averaged)", "OHID Fingertips (ONS), OGL v3.0"),
    ("population", "Population", "people, mid-2025", "ONS mid-year population estimates, OGL v3.0"),
    ("pct_65_plus", "Aged 65 and over", "% of people, mid-2025", "ONS mid-year population estimates, OGL v3.0"),
    ("waits_per_1000", "Waits per 1,000 people", "hospital waits per 1,000 residents, August 2026", "NHS England RTT; ONS population"),
    ("gva_per_head_gbp", "Economic output per head", "£ GVA per head (ITL3, population-weighted)", "ONS regional GVA (balanced), OGL v3.0"),
    ("acute_trusts_5pct", "NHS hospital trusts serving the area", "acute/specialist trusts with 5%+ of its waits", "NHS England RTT"),
    ("consultants_per_100k", "Consultants per 100,000 people", "FTE, shared out by where trusts' patients live",
     "NHS England Digital, NHS Workforce Statistics, OGL v3.0"),
    ("doctors_per_100k", "Hospital doctors per 100,000 people", "FTE, all grades, shared out the same way",
     "NHS England Digital, NHS Workforce Statistics, OGL v3.0"),
    ("independent_share", "Independent providers' share of waits", "% of the area's waits", "NHS England RTT"),
    ("people_per_km2", "Population density", "people per km2", "ONS population and ICB boundaries, OGL v3.0"),
    ("km_to_acute_hospital", "Distance to nearest NHS hospital", "km, straight line from GP practices (middle value)",
     "NHS England ODS, NHS England Digital GP appointments"),
]


def main():
    core = json.loads((HERE / "facts_core.json").read_text())
    t = lad_table()
    pop = population(t)
    ft, ft_unmatched = fingertips(t)
    gv, gva_unmatched, gva_year = gva(t)
    trusts5, indep, largest, raw, types = provider_mix()
    doc, doc_info = doctors(raw, types, pop)
    dens, km2 = density(pop)
    dist, dist_info = distance(types)

    outcome = pd.DataFrame(core["s2_overall_by_area"]["table"]).set_index("code")
    df = pd.DataFrame(index=sorted(CODE_TO_NAME))
    df["area"] = [A.name(CODE_TO_NAME[c]) for c in df.index]
    df["share_under_18"] = pd.to_numeric(outcome.a)
    df["share_over_52"] = pd.to_numeric(outcome.c)
    df["waits"] = pd.to_numeric(outcome.waits)
    df = df.join(pop).join(ft).join(gv)
    df["waits_per_1000"] = df.waits / df.population * 1000
    df["acute_trusts_5pct"] = pd.Series({E54[k]: v for k, v in trusts5.items()})
    df["independent_share"] = pd.Series({E54[k]: v for k, v in indep.items()})
    df["largest_provider_share"] = pd.Series({E54[k]: v for k, v in largest.items()})
    df = df.join(doc[["consultants_per_100k", "doctors_per_100k"]]).join(dens).join(dist)
    df.to_csv(HERE / "data/area_variables.csv")

    tests = len(VARIABLES) * 2
    results = []
    for col, label, unit, src in VARIABLES:
        r = {"variable": col, "label": label, "unit": unit, "source": src}
        for oc in ("share_under_18", "share_over_52"):
            r[oc] = spearman(df[col], df[oc])
        best = max((r["share_under_18"], r["share_over_52"]), key=lambda s: abs(s["rho"] or 0))
        r["earns_mention"] = any(abs(r[o]["rho"] or 0) >= 0.35 and r[o]["p"] < 0.05 for o in ("share_under_18", "share_over_52"))
        r["survives_bonferroni"] = any(r[o]["p"] < 0.05 / tests for o in ("share_under_18", "share_over_52"))
        r["strongest_rho"] = best["rho"]
        r["values"] = {df.loc[c, "area"]: (None if pd.isna(df.loc[c, col]) else round(float(df.loc[c, col]), 2)) for c in df.index}
        results.append(r)
    # the two outcomes against each other and against themselves a year ago, for context
    core["s4_correlates"] = {
        "caveat": CAVEAT, "rule": "earns a mention if |rho| >= 0.35 and permutation p < 0.05 on at least one outcome",
        "tests": tests, "bonferroni_p": round(0.05 / tests, 4), "results": results,
        "outcomes": {"share_under_18": {df.loc[c, "area"]: (None if pd.isna(v) else v) for c, v in df.share_under_18.items()},
                     "share_over_52": {df.loc[c, "area"]: (None if pd.isna(v) else v) for c, v in df.share_over_52.items()}},
        "areas_with_outcomes": int(df.share_under_18.notna().sum()),
        "mapping": {"councils": int(len(t)), "population_total": int(pop.population.sum()),
                    "fingertips_unmatched_upper_tier": ft_unmatched, "gva_year": gva_year, "gva_unmatched_itl3": gva_unmatched,
                    "doctors": doc_info, "distance": dist_info, "area_km2_total": round(float(km2.sum()), 0)},
        "code": f"{SCRIPT}:main"}
    (HERE / "facts.json").write_text(json.dumps(core, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))

    print(f"\n== 4. Correlates, {int(df.share_under_18.notna().sum())} areas with outcomes. {CAVEAT}")
    print(f"   population total {int(pop.population.sum()):,}; councils {len(t)}; Fingertips unmatched {ft_unmatched}; "
          f"GVA {gva_year}, unmatched {gva_unmatched}; doctors {doc_info}; distance {dist_info}")
    for r in sorted(results, key=lambda r: -abs(r["strongest_rho"] or 0)):
        u, o = r["share_under_18"], r["share_over_52"]
        tag = "MENTION" if r["earns_mention"] else "too weak"
        print(f"  {r['label']:<40} under18 rho {u['rho']:>5} p {u['p']:<6} n {u['n']} | over52 rho {o['rho']:>5} p {o['p']:<6} "
              f"n {o['n']}  {tag}{' (Bonferroni ok)' if r['survives_bonferroni'] else ''}")
    print(df.round(2).to_string())


if __name__ == "__main__":
    main()
