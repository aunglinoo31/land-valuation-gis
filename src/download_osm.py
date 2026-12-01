"""Download the OpenStreetMap accessibility layers ONCE (build time) and store them
in data/layers/osm/*.gpkg. The web application never calls OSM at run time.

    python -m src.download_osm
"""
from __future__ import annotations

import json
from datetime import date

import geopandas as gpd
import osmnx as ox

from .config import CFG, Paths
from .meta import OSM_LAYERS
from .parsing import load_study_area

MARGIN_DEG = 0.03   # ~3 km so facilities just outside the boundary still count


def main():
    P = Paths().ensure()
    ox.settings.use_cache = True
    ox.settings.requests_timeout = 300
    if not P.study_area.exists():      # official İlçe boundary from OSM (saved once)
        sa = CFG["study_area"]
        b = ox.geocode_to_gdf(f"{sa['name']}, {sa['province']}, Türkiye")[["geometry"]]
        b["name"] = sa["name"]
        b.to_file(P.study_area, driver="GeoJSON")
        print("  study area boundary saved:", P.study_area)
    w, s, e, n = load_study_area(P).bounds
    bbox = (w - MARGIN_DEG, s - MARGIN_DEG, e + MARGIN_DEG, n + MARGIN_DEG)   # left, bottom, right, top
    counts = {}
    for name, tags in OSM_LAYERS.items():
        try:
            g = ox.features_from_bbox(bbox, tags)
            g = g.reset_index()[["geometry"] + [c for c in ("name",) if c in g.columns]]
            g = gpd.GeoDataFrame(g, geometry="geometry", crs=4326)
        except Exception as ex:          # osmnx raises when nothing is found
            print(f"  {name}: nothing found ({ex.__class__.__name__})")
            g = gpd.GeoDataFrame({"name": []}, geometry=[], crs=4326)
        g.to_file(P.osm_layer(name), driver="GPKG")
        counts[name] = len(g)
        print(f"  {name}: {len(g)} features")
    try:   # optional mahalle boundaries for the mahalle price index
        m = ox.features_from_bbox(bbox, {"boundary": "administrative", "admin_level": ["8", "9", "10"]})
        m = m[m.geom_type.isin(["Polygon", "MultiPolygon"])].reset_index()
        if len(m) and not P.mahalle.exists():
            m[["name", "admin_level", "geometry"]].to_file(P.mahalle, driver="GeoJSON")
            print(f"  mahalle boundaries: {len(m)}")
    except Exception:
        print("  mahalle boundaries: not available (optional)")
    P.osm_meta.write_text(json.dumps({"downloaded": str(date.today()), "bbox": bbox, "counts": counts,
                                      "source": "OpenStreetMap contributors (ODbL) via Overpass API / osmnx "
                                                + ox.__version__}, indent=2))
    print("Saved to", P.osm, "— study area:", CFG["study_area"]["name"])


if __name__ == "__main__":
    main()
