"""
kitchen/sources/ambulance_areas.py - which ambulance service covers each council area, and the map shapes.

There's no official boundary file for England's 11 ambulance services, so their areas are built
from council areas (local authority districts): each English district goes to the service for its
region, with named exceptions where a service doesn't follow region lines.

What this script does, in plain English:
  LICENCE  Prints the ONS geography licence page (Open Government Licence) and stops if it's not open.
  FETCH    ONS Open Geography Portal:
             Local Authority Districts (May 2026) Boundaries UK BUC - every UK council area,
               ultra-generalised, in British National Grid (metres)
             LAD25 to region lookup (England)
  BUILD    district -> region -> ambulance service, with these exceptions:
             North Lincolnshire, North East Lincolnshire: East Midlands Ambulance Service
               (they're in the Yorkshire and the Humber region)
             South East region, split three ways: South East Coast (Kent, Medway, Surrey, East and
               West Sussex, Brighton and Hove), Isle of Wight (its own service) and South Central
               (Berkshire, Buckinghamshire, Milton Keynes, Oxfordshire, Hampshire, Southampton,
               Portsmouth)
           Scotland, Wales and Northern Ireland are kept for the map as "other nation".
  CHECK    Every English district gets exactly one of the 11 services; every service gets areas.
  WRITE    kitchen/ambulance_areas.json (the lookup), data/raw/ambulance_areas/lad_2026_uk_buc.geojson
  REPORT   A coverage summary.

Approximation: council boundaries don't match ambulance service boundaries exactly; a few border
places are served by a neighbouring service. Say so wherever the map is shown.

Run it with:   python kitchen/sources/ambulance_areas.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import KITCHEN_DIR, check_licence, coverage_summary, download, raw_dir, stop_source, update_registry  # noqa: E402

SOURCE = "ambulance_areas"
LICENCE_PAGE = "https://www.ons.gov.uk/methodology/geography/licences"
BASE = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/"
LAD = BASE + "Local_Authority_Districts_May_2026_Boundaries_UK_BUC/FeatureServer/0/query?where=1%3D1&outFields=LAD26CD,LAD26NM&outSR=27700&f=geojson"
REGIONS = BASE + "LAD25_RGN25_EN_LU_v2/FeatureServer/0/query?where=1%3D1&outFields=LAD25CD,LAD25NM,RGN25NM&f=json"
RAW = raw_dir(SOURCE)
OUT = KITCHEN_DIR / "ambulance_areas.json"

SERVICES = {"RX6": "North East", "RX7": "North West", "RX8": "Yorkshire", "RX9": "East Midlands",
            "RYA": "West Midlands", "RYC": "East of England", "RRU": "London", "RYD": "South East Coast",
            "RYE": "South Central", "RYF": "South West", "R1F": "Isle of Wight"}
BY_REGION = {"North East": "RX6", "North West": "RX7", "Yorkshire and The Humber": "RX8", "East Midlands": "RX9",
             "West Midlands": "RYA", "East of England": "RYC", "London": "RRU", "South West": "RYF",
             "South East": "RYE"}
EXCEPTIONS = {"North Lincolnshire": "RX9", "North East Lincolnshire": "RX9", "Isle of Wight": "R1F"}
SOUTH_EAST_COAST = [
    # Kent and Medway
    "Ashford", "Canterbury", "Dartford", "Dover", "Folkestone and Hythe", "Gravesham", "Maidstone", "Sevenoaks",
    "Swale", "Thanet", "Tonbridge and Malling", "Tunbridge Wells", "Medway",
    # Surrey
    "Elmbridge", "Epsom and Ewell", "Guildford", "Mole Valley", "Reigate and Banstead", "Runnymede", "Spelthorne",
    "Surrey Heath", "Tandridge", "Waverley", "Woking",
    # East Sussex, West Sussex, Brighton and Hove
    "Eastbourne", "Hastings", "Lewes", "Rother", "Wealden",
    "Adur", "Arun", "Chichester", "Crawley", "Horsham", "Mid Sussex", "Worthing", "Brighton and Hove"]
ATTRIBUTION = ("Source: Office for National Statistics licensed under the Open Government Licence v.3.0. "
               "Contains OS data © Crown copyright and database right 2026")


def main():
    is_open, _ = check_licence(SOURCE, LICENCE_PAGE)
    if not is_open:
        return stop_source(SOURCE, "no open licence found on the ONS geography licences page", "unknown")
    shapes = json.loads(download(LAD, RAW, name="lad_2026_uk_buc.geojson").read_text())["features"]
    regions = {f["attributes"]["LAD25CD"]: f["attributes"]["RGN25NM"]
               for f in json.loads(download(REGIONS, RAW, name="lad25_rgn25_en_lu.json").read_text())["features"]}

    lookup, unmatched = {}, []
    coast = set(SOUTH_EAST_COAST)
    for f in shapes:
        code, name = f["properties"]["LAD26CD"], f["properties"]["LAD26NM"]
        if not code.startswith("E"):
            nation = {"S": "Scotland", "W": "Wales", "N": "Northern Ireland"}[code[0]]
            lookup[code] = {"name": name, "service_code": None, "service": None, "nation": nation}
            continue
        region = regions.get(code)
        if region is None:
            unmatched.append(f"{code} {name}")
            continue
        service = EXCEPTIONS.get(name) or ("RYD" if region == "South East" and name in coast else BY_REGION[region])
        lookup[code] = {"name": name, "service_code": service, "service": SERVICES[service], "nation": "England",
                        "region": region}
        coast.discard(name)

    if unmatched or coast:
        raise SystemExit(f"ambulance_areas: districts without a region {unmatched}; South East Coast names not found {sorted(coast)}")
    counts = {SERVICES[c]: sum(v["service_code"] == c for v in lookup.values()) for c in SERVICES}
    if min(counts.values()) == 0:
        raise SystemExit(f"ambulance_areas: a service has no areas: {counts}")

    OUT.write_text(json.dumps({
        "_about": ("Council area (local authority district, May 2026) -> ambulance service. Built from ONS region "
                   "lookups with named exceptions (see kitchen/sources/ambulance_areas.py). Approximate: council "
                   "boundaries don't follow ambulance service boundaries exactly at a few borders. " + ATTRIBUTION),
        "services": SERVICES, "districts": lookup}, indent=1) + "\n")
    update_registry(SOURCE, url=BASE + "Local_Authority_Districts_May_2026_Boundaries_UK_BUC", status="ingested",
                    licence="Open Government Licence v3.0", first_period="2026-05", last_period="2026-05",
                    note="Council areas (May 2026, ultra-generalised) and LAD25 region lookup, joined to ambulance "
                         "services in kitchen/ambulance_areas.json. Attribution: " + ATTRIBUTION)
    coverage_summary(SOURCE, len(lookup), ["May 2026"], list(lookup), match=False, notes=[
        f"English districts:   {sum(v['nation'] == 'England' for v in lookup.values())}",
        "per service:         " + ", ".join(f"{k} {v}" for k, v in counts.items()),
        f"other nations:       {sum(v['nation'] != 'England' for v in lookup.values())} council areas (grey on maps)",
        f"attribution:         {ATTRIBUTION}"])


if __name__ == "__main__":
    main()
