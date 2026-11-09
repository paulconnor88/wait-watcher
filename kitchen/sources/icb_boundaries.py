"""
kitchen/sources/icb_boundaries.py - ONS boundaries of England's 36 local NHS areas (ICBs, April 2026).

For maps: each area's outline, so a measure can be shaded by area.

What this script does, in plain English:
  LICENCE  Prints the ONS geography licence page (Open Government Licence) and stops if it's not open.
  FETCH    Downloads "Integrated Care Boards (April 2026) Boundaries EN BSC" from the ONS Open
           Geography Portal as GeoJSON, in British National Grid (metres), so it can be drawn
           without a map library. BSC = generalised to 200 m and clipped to the coastline: right
           for a small map.
  CHECK    36 areas, each with an E54 code and a name.
  WRITE    data/raw/icb_boundaries/icb_2026_bsc.geojson
  REPORT   A coverage summary.

Attribution, required whenever the boundaries are shown:
  Source: Office for National Statistics licensed under the Open Government Licence v.3.0
  Contains OS data © Crown copyright and database right 2026

Run it with:   python kitchen/sources/icb_boundaries.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import check_licence, coverage_summary, download, raw_dir, stop_source, update_registry  # noqa: E402

SOURCE = "icb_boundaries"
LICENCE_PAGE = "https://www.ons.gov.uk/methodology/geography/licences"
SERVICE = ("https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/"
           "Integrated_Care_Boards_April_2026_Boundaries_EN_BSC/FeatureServer/0/query")
QUERY = "?where=1%3D1&outFields=ICB26CD,ICB26NM&outSR=27700&f=geojson"
ATTRIBUTION = ("Source: Office for National Statistics licensed under the Open Government Licence v.3.0. "
               "Contains OS data © Crown copyright and database right 2026")
RAW = raw_dir(SOURCE)


def main():
    is_open, _ = check_licence(SOURCE, LICENCE_PAGE)
    if not is_open:
        return stop_source(SOURCE, "no open licence found on the ONS geography licences page", "unknown")
    path = download(SERVICE + QUERY, RAW, name="icb_2026_bsc.geojson")
    features = json.loads(path.read_text())["features"]
    codes = [f["properties"]["ICB26CD"] for f in features]
    if len(features) != 36 or not all(c.startswith("E54") for c in codes):
        raise SystemExit(f"icb_boundaries: expected 36 ICBs with E54 codes, got {len(features)}")
    update_registry(SOURCE, url=SERVICE.rsplit("/FeatureServer", 1)[0], status="ingested",
                    licence="Open Government Licence v3.0", first_period="2026-04", last_period="2026-04",
                    note="April 2026 ICB boundaries, generalised (BSC), British National Grid. Attribution: " + ATTRIBUTION)
    coverage_summary(SOURCE, len(features), ["April 2026"], codes, match=False,
                     notes=[f"areas:               {len(features)} (England's local NHS areas)",
                            f"attribution:         {ATTRIBUTION}"])


if __name__ == "__main__":
    main()
