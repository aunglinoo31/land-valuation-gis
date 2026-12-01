"""Feature definitions and metadata (source, date, resolution) used for the
data dictionary, the shapefile aliases and the model input order."""
from __future__ import annotations

from .config import CFG

G = CFG["features"]["gee"]
RES = CFG["features"]["grid_res_m"]
BUF = CFG["features"]["buffer_m"]

# Bands exported by gee/02_export_feature_rasters.js (ORDER MATTERS)
GEE_BANDS = ["ndvi", "ndbi", "mndwi", "ntl", "elevation", "slope",
             "builtup_share", "tree_share", "crop_share", "builtup_change"]

# OpenStreetMap layers -> distance features
OSM_LAYERS = {
    "main_roads": {"highway": ["motorway", "trunk", "primary", "secondary",
                               "motorway_link", "trunk_link", "primary_link"]},
    "transit": {"highway": ["bus_stop"], "amenity": ["bus_station"],
                "railway": ["station", "halt", "tram_stop", "subway_entrance"],
                "public_transport": ["station"]},
    "schools": {"amenity": ["school", "university", "college", "kindergarten"]},
    "hospitals": {"amenity": ["hospital", "clinic"], "healthcare": ["hospital", "clinic"]},
    "parks": {"leisure": ["park", "garden", "playground"]},
    "water": {"natural": ["coastline", "water"], "waterway": ["river", "canal"]},
}
OSM_LABELS = {"main_roads": "Main road", "transit": "Public transport stop / station",
              "schools": "School / university", "hospitals": "Hospital / clinic",
              "parks": "Park / garden", "water": "Coast / river / lake"}

DIST_BANDS = ["dist_centre"] + [f"dist_{k}" for k in OSM_LAYERS]
SPATIAL_FEATURES = GEE_BANDS + DIST_BANDS          # bands of feature_stack.tif
STACK_BANDS = SPATIAL_FEATURES + ["study_mask"]

AD_FEATURES = ["imar_cat", "emsal", "gabari", "area_m2", "tapu_cat"]
ALL_FEATURES = AD_FEATURES + SPATIAL_FEATURES       # 22 "raw" features

IMAR_CATS = CFG["categories"]["imar"]
TAPU_CATS = CFG["categories"]["tapu"]

_s2 = f"Sentinel-2 L2A SR median composite {G['s2_start']}..{G['s2_end']}, 10 m, mean within {BUF} m"
_osm = "OpenStreetMap via Overpass (osmnx), download date in osm_metadata.json"

# name: (unit, source, date, resolution, description)
META = {
    "point_id": ("-", "Generated", "-", "-", "Anonymous listing id (public). Maps to İlan No only in the private appendix"),
    "ilan_no": ("-", "Listing site", "collection period", "-", "İlan No (PRIVATE dataset only)"),
    "url": ("-", "Listing site", "collection period", "-", "Listing URL reference (PRIVATE dataset only)"),
    "kimden": ("-", "Listing site", "collection period", "-", "Seller type Sahibinden/Emlak Ofisi (PRIVATE only)"),
    "source": ("-", "Generated", "-", "-", "'collected' (manual collection) or 'upload' (added through the app)"),
    "ilan_tarihi": ("date", "Listing site", "collection period", "-", "Listing date (İlan Tarihi)"),
    "latitude": ("deg", "Listing map pin, manual", "collection period", "~10 m", "Parcel centroid latitude WGS84"),
    "longitude": ("deg", "Listing map pin, manual", "collection period", "~10 m", "Parcel centroid longitude WGS84"),
    "x": ("m", "Projected", "-", "-", f"Easting, {CFG['study_area']['crs_projected']}"),
    "y": ("m", "Projected", "-", "-", f"Northing, {CFG['study_area']['crs_projected']}"),
    "fiyat_tl": ("TL", "Listing site", "collection period", "-", "Asking price (Fiyat)"),
    "area_m2": ("m²", "Listing site", "collection period", "-", "Parcel area (m²)"),
    "unit_tl_m2": ("TL/m²", "Computed", "-", "-", "LABEL: unit price = fiyat_tl / area_m2"),
    "imar_durumu": ("text", "Listing site", "collection period", "-", "Zoning status as written in the ad"),
    "imar_cat": ("class", "Derived", "-", "-", f"Harmonised zoning class: {', '.join(IMAR_CATS)}"),
    "emsal": ("ratio", "Listing site", "collection period", "-", "Kaks / Emsal (floor area ratio); missing filled by zoning median"),
    "gabari": ("m", "Listing site", "collection period", "-", "Gabari (max building height)"),
    "tapu_durumu": ("text", "Listing site", "collection period", "-", "Title deed status as written in the ad"),
    "tapu_cat": ("class", "Derived", "-", "-", f"Harmonised deed class: {', '.join(TAPU_CATS)}"),
    "ndvi": ("index", "Copernicus Sentinel-2 (GEE COPERNICUS/S2_SR_HARMONIZED)", f"{G['s2_start']}..{G['s2_end']}", "10 m → 30 m", "NDVI (B8-B4)/(B8+B4), " + _s2),
    "ndbi": ("index", "Copernicus Sentinel-2 (GEE)", f"{G['s2_start']}..{G['s2_end']}", "20 m → 30 m", "NDBI (B11-B8)/(B11+B8), " + _s2),
    "mndwi": ("index", "Copernicus Sentinel-2 (GEE)", f"{G['s2_start']}..{G['s2_end']}", "20 m → 30 m", "MNDWI (B3-B11)/(B3+B11), " + _s2),
    "ntl": ("nW/cm²/sr", "NOAA VIIRS DNB monthly (GEE NOAA/VIIRS/DNB/MONTHLY_V1/VCMSLCFG)", str(G["viirs_year"]), "463 m", f"Mean night-time light radiance, mean within {BUF} m"),
    "elevation": ("m", "NASA SRTM v3 (GEE USGS/SRTMGL1_003)", "2000", "30 m", "Elevation above sea level"),
    "slope": ("deg", "Derived from SRTM", "2000", "30 m", "Terrain slope"),
    "builtup_share": ("0-1", "ESA WorldCover v200 (GEE ESA/WorldCover/v200)", str(G["worldcover_year"]), "10 m → 30 m", f"Share of built-up land cover within {BUF} m"),
    "tree_share": ("0-1", "ESA WorldCover v200", str(G["worldcover_year"]), "10 m → 30 m", f"Share of tree cover within {BUF} m"),
    "crop_share": ("0-1", "ESA WorldCover v200", str(G["worldcover_year"]), "10 m → 30 m", f"Share of cropland within {BUF} m"),
    "builtup_change": ("m² per 100 m cell", "JRC GHSL GHS-BUILT-S R2023A (GEE JRC/GHSL/P2023A/GHS_BUILT_S)", f"{G['ghsl_from']}→{G['ghsl_to']}", "100 m", "Change in built-up surface (urban growth)"),
    "dist_centre": ("m", "City centre point in config.yaml", "-", f"{RES} m grid", "Euclidean distance to city centre"),
}
for _k, _lab in OSM_LABELS.items():
    META[f"dist_{_k}"] = ("m", "OpenStreetMap (osmnx)", "see osm_metadata.json", f"{RES} m grid",
                          f"Euclidean distance to nearest {_lab.lower()}. {_osm}")
META.update({
    "pred_oof_tl_m2": ("TL/m²", "Model", "-", "-", "Out-of-fold (spatial CV) predicted unit price of the active model"),
    "price_ratio": ("ratio", "Model", "-", "-", "asking unit price / predicted unit price"),
    "value_class": ("class", "Model", "-", "-", "Underpriced / Fair / Overpriced (±fair_band)"),
})

# Shapefile field names are limited to 10 characters
SHP_ALIAS = {
    "ilan_tarihi": "ilan_trh", "imar_durumu": "imar_dur", "tapu_durumu": "tapu_dur",
    "builtup_share": "bltup_shr", "builtup_change": "bltup_chg", "dist_centre": "d_centre",
    "dist_main_roads": "d_mainrd", "dist_transit": "d_transit", "dist_schools": "d_school",
    "dist_hospitals": "d_hospit", "dist_parks": "d_park", "dist_water": "d_water",
    "pred_oof_tl_m2": "pred_oof", "price_ratio": "price_rat", "value_class": "val_class",
}
