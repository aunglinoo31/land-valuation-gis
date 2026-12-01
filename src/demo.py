"""SYNTHETIC demo data for testing the code before the real data exist.

    python -m src.demo            # writes demo_data/  (never use it in the report!)
    set LVS_DATA_ROOT=demo_data   (PowerShell: $env:LVS_DATA_ROOT="demo_data")
    python -m src.pipeline all

All values are random. The real project must use manually collected listings,
the GEE export and the OSM download.
"""
from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from affine import Affine
from scipy import ndimage
from shapely.geometry import LineString, Point, box

from .config import CFG, Paths
from .meta import GEE_BANDS
from .rasters import CRS, RES, cell_centres, to_lonlat, to_xy


def smooth_field(rng, shape, sigma):
    f = ndimage.gaussian_filter(rng.normal(size=shape), sigma)
    return (f - f.mean()) / (f.std() + 1e-9)


def main(root="demo_data", n=360, seed=7):
    rng = np.random.default_rng(seed)
    P = Paths(root).ensure()
    (P.root / "DEMO_DATA.txt").write_text("SYNTHETIC DEMO DATA — not real listings. Do not use in the report.\n")
    w, s, e, nn = CFG["study_area"]["bbox"]
    gpd.GeoDataFrame({"name": [CFG["study_area"]["name"] + " (demo bbox)"]},
                     geometry=[box(w, s, e, nn)], crs=4326).to_file(P.study_area, driver="GeoJSON")
    (x0, x1), (y0, y1) = [np.array(v) for v in zip(*[to_xy(w, s), to_xy(e, nn)])]
    pad = 2000
    x0, y0, x1, y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    tr = Affine(RES, 0, np.floor(x0), 0, -RES, np.ceil(y1))
    shape = (int((y1 - y0) // RES), int((x1 - x0) // RES))
    xs, ys = cell_centres(shape, tr)
    cx, cy = to_xy(*CFG["study_area"]["city_centre"])
    d = np.hypot(xs - cx, ys - cy)
    urban = np.clip(np.exp(-d / 2500) + 0.15 * smooth_field(rng, shape, 25), 0, 1)
    elev = 280 + 0.04 * (ys - cy) + 120 * smooth_field(rng, shape, 60) + 0.02 * d
    slope = np.degrees(np.arctan(np.hypot(*np.gradient(elev, RES))))
    river = np.abs((xs - cx) - 0.3 * (ys - cy)) < 60
    bands = {
        "ndvi": np.clip(0.65 - 0.5 * urban + 0.08 * smooth_field(rng, shape, 8), -0.2, 0.9),
        "ndbi": np.clip(-0.25 + 0.4 * urban + 0.05 * smooth_field(rng, shape, 8), -0.6, 0.5),
        "mndwi": np.where(river, 0.4, -0.4 + 0.05 * smooth_field(rng, shape, 6)),
        "ntl": np.clip(40 * urban ** 1.5 + 0.5 * rng.random(shape), 0, None),
        "elevation": elev, "slope": slope,
        "builtup_share": np.clip(urban + 0.05 * rng.normal(size=shape), 0, 1),
        "tree_share": np.clip(0.5 - 0.5 * urban + 0.2 * smooth_field(rng, shape, 20), 0, 1),
        "crop_share": np.clip(0.4 * (1 - urban) + 0.2 * smooth_field(rng, shape, 30), 0, 1),
        "builtup_change": np.clip(600 * np.exp(-((d - 3000) / 1500) ** 2) + 80 * smooth_field(rng, shape, 15), 0, None),
    }
    arr = np.stack([bands[b] for b in GEE_BANDS]).astype("float32")
    with rasterio.open(P.gee_features, "w", driver="GTiff", dtype="float32", count=len(GEE_BANDS),
                       height=shape[0], width=shape[1], crs=CRS, transform=tr, compress="deflate") as dst:
        dst.write(arr)
        dst.descriptions = tuple(GEE_BANDS)

    # synthetic OSM layers
    def pts(k, spread):
        return [Point(cx + rng.normal(0, spread), cy + rng.normal(0, spread)) for _ in range(k)]
    layers = {
        "main_roads": [LineString([(x0, cy + 300), (x1, cy - 500)]), LineString([(cx - 200, y0), (cx + 400, y1)]),
                       LineString([(x0, y0 + 3000), (cx, cy)])],
        "transit": pts(60, 1800), "schools": pts(25, 2500), "hospitals": pts(4, 1500),
        "parks": [p.buffer(80) for p in pts(15, 2000)],
        "water": [LineString([(cx - 0.3 * 12000, cy - 12000), (cx + 0.3 * 12000, cy + 12000)])],
    }
    for k, g in layers.items():
        gpd.GeoDataFrame({"name": [f"demo {k}"] * len(g)}, geometry=g, crs=CRS).to_crs(4326) \
            .to_file(P.osm_layer(k), driver="GPKG")
    P.osm_meta.write_text('{"downloaded": "DEMO", "counts": {}}')

    # synthetic listings
    lx = cx + rng.normal(0, 2600, n * 2)
    ly = cy + rng.normal(0, 2600, n * 2)
    inside = (lx > x0 + pad) & (lx < x1 - pad) & (ly > y0 + pad) & (ly < y1 - pad)
    lx, ly = lx[inside][:n], ly[inside][:n]
    col, row = ~tr * (lx, ly)
    row, col = row.astype(int), col.astype(int)
    u = urban[row, col]
    dist = np.hypot(lx - cx, ly - cy)
    imar = rng.choice(["Konut", "Ticari", "Ticari + Konut", "Sanayi", "Tarla", "Bağ & Bahçe", "Villa"],
                      n, p=[.42, .1, .1, .08, .18, .07, .05])
    eff = {"Konut": .6, "Ticari": 1.0, "Ticari + Konut": .9, "Sanayi": .3, "Tarla": -.6, "Bağ & Bahçe": -.4, "Villa": .5}
    emsal = np.where(np.isin(imar, ["Tarla", "Bağ & Bahçe"]), np.nan, rng.choice([.3, .6, .9, 1.2, 1.5, 2.0], n))
    area = np.round(np.exp(rng.normal(6.4, .9, n)) + 120)
    field = smooth_field(rng, shape, 40)[row, col]
    logu = (7.4 + 1.2 * u - 0.00008 * dist + np.vectorize(eff.get)(imar) + 0.35 * np.nan_to_num(emsal)
            - 0.12 * np.log(area) + 0.2 * field + rng.normal(0, .22, n))
    unit = np.exp(logu)
    price = np.round(unit * area, -3)
    lon, lat = to_lonlat(lx, ly)
    dates = pd.Timestamp(CFG["collection"]["start"]) + pd.to_timedelta(rng.integers(0, 55, n), "D")
    tapu = rng.choice(["Müstakil Parsel", "Hisseli Tapu", "Tahsis", "Belirtilmemiş"], n, p=[.6, .25, .05, .1])
    gab = np.where(np.isnan(emsal), "Belirtilmemiş", rng.choice(["6.50", "9.50", "12.50", "15.50"], n))
    df = pd.DataFrame({
        "ilan_no": rng.integers(1_100_000_000, 1_299_999_999, n).astype(str),
        "ilan_tarihi": dates.strftime("%Y-%m-%d"),
        "url": [f"https://example.invalid/demo/{i}" for i in range(n)],
        "latitude": np.round(lat, 6), "longitude": np.round(lon, 6), "mahalle": "",
        "imar_durumu": imar, "area_m2": area.astype(int), "fiyat_tl": price.astype(int),
        "emsal": [("Belirtilmemiş" if np.isnan(v) else f"{v:.2f}") for v in emsal],
        "gabari": gab, "tapu_durumu": tapu,
        "kimden": rng.choice(["Sahibinden", "Emlak Ofisinden"], n), "collected_on": dates.strftime("%Y-%m-%d"),
        "notes": "SYNTHETIC",
    })
    df.to_csv(P.listings_raw, index=False, encoding="utf-8")
    print(f"Demo data written to {P.root} ({n} synthetic listings, grid {shape})")


if __name__ == "__main__":
    main()
