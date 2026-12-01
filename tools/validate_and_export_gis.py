import os
import pandas as pd
import geopandas as gpd
from shapely.geometry import Point, box

# --- CONFIGURATION ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXCEL_PATH = os.path.join(BASE_DIR, "data", "private", "listings_raw.xlsx")
SHEET_NAME = "Listings"
BOUNDARY_PATH = os.path.join(BASE_DIR, "data", "layers", "study_area.geojson")
OUTPUT_DIR = os.path.join(BASE_DIR, "data", "processed")
OUTPUT_GPKG = os.path.join(OUTPUT_DIR, "serdivan_parcels.gpkg")
OUTPUT_SHP = os.path.join(OUTPUT_DIR, "serdivan_parcels.shp")

# Fallback Serdivan bounding box (used only if BOUNDARY_PATH does not exist)
SERDIVAN_BBOX = box(30.22, 40.68, 30.40, 40.82)  # (minx, miny, maxx, maxy)


def parse_coordinates(df: pd.DataFrame) -> tuple[pd.DataFrame, str, str]:
    """Extract numeric latitude and longitude from either separate columns or `koordinat`."""
    lat_col = next((c for c in df.columns if "lat" in str(c).lower() or "enlem" in str(c).lower()), None)
    lon_col = next((c for c in df.columns if "lon" in str(c).lower() or "boylam" in str(c).lower()), None)

    if lat_col and lon_col:
        df[lat_col] = pd.to_numeric(df[lat_col], errors="coerce")
        df[lon_col] = pd.to_numeric(df[lon_col], errors="coerce")
        return df, lat_col, lon_col

    if "koordinat" in df.columns:
        split_coords = df["koordinat"].astype(str).str.split(",", n=1, expand=True)
        df["latitude"] = pd.to_numeric(split_coords[0].str.strip(), errors="coerce")
        df["longitude"] = pd.to_numeric(split_coords[1].str.strip(), errors="coerce") if split_coords.shape[1] > 1 else pd.NA
        return df, "latitude", "longitude"

    raise ValueError(f"Could not detect coordinate columns. Found columns: {list(df.columns)}")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 1. Load Listings sheet from Excel
    df = pd.read_excel(EXCEL_PATH, sheet_name=SHEET_NAME)
    df = df.dropna(how="all").copy()

    # Keep only rows that have at least one input column (A:N) populated
    input_cols = [c for c in df.columns if c not in ("unit_tl_m2", "check")]
    df = df.dropna(subset=input_cols, how="all").copy()

    # Compute unit_tl_m2 fallback if Excel hasn't cached formula values yet
    if "area_m2" in df.columns and "fiyat_tl" in df.columns:
        area = pd.to_numeric(df["area_m2"], errors="coerce")
        price = pd.to_numeric(df["fiyat_tl"], errors="coerce")
        if "unit_tl_m2" not in df.columns or df["unit_tl_m2"].isna().all():
            df["unit_tl_m2"] = (price / area).where(area > 0)

    df, lat_col, lon_col = parse_coordinates(df)

    # 2. Check for missing or duplicate coordinates
    missing_coords = df[df[lat_col].isna() | df[lon_col].isna()]
    if not missing_coords.empty:
        print(f"[WARNING] {len(missing_coords)} rows have missing/invalid coordinates and will be excluded from GIS export.")
        df_valid_coords = df.dropna(subset=[lat_col, lon_col]).copy()
    else:
        df_valid_coords = df.copy()

    dup_mask = df_valid_coords.duplicated(subset=[lat_col, lon_col], keep=False)
    print(f"[CHECK] Rows with duplicate coordinates: {dup_mask.sum()} / {len(df_valid_coords)}")
    if dup_mask.sum() > 0:
        print(df_valid_coords.loc[dup_mask, [lat_col, lon_col]].value_counts())

    # 3. Convert to GeoDataFrame (WGS84 - EPSG:4326)
    geometry = [Point(xy) for xy in zip(df_valid_coords[lon_col], df_valid_coords[lat_col])]
    gdf = gpd.GeoDataFrame(df_valid_coords, geometry=geometry, crs="EPSG:4326")

    # 4. Spatial Boundary Validation (official study_area polygon if available, otherwise BBox)
    if os.path.exists(BOUNDARY_PATH):
        print(f"[INFO] Validating points against boundary: {BOUNDARY_PATH}")
        boundary = gpd.read_file(BOUNDARY_PATH).to_crs("EPSG:4326")
        serdivan_poly = boundary.geometry.union_all()
        gdf["inside_serdivan"] = gdf.geometry.within(serdivan_poly)
    else:
        print("[INFO] Boundary file not found; validating against Serdivan bounding box.")
        gdf["inside_serdivan"] = gdf.geometry.within(SERDIVAN_BBOX)

    outside = gdf[~gdf["inside_serdivan"]]
    print(f"[CHECK] Points inside Serdivan: {gdf['inside_serdivan'].sum()} / {len(gdf)}")
    if not outside.empty:
        cols_to_show = [c for c in ["ilan_no", "mahalle", lat_col, lon_col] if c in outside.columns]
        print("[WARNING] Rows falling OUTSIDE Serdivan boundary:")
        print(outside[cols_to_show].to_string(index=False))

    # Ensure string columns don't have mixed object types that break GPKG/SHP export
    for col in gdf.columns:
        if col != "geometry" and gdf[col].dtype == "object":
            gdf[col] = gdf[col].astype(str).replace({"nan": None, "None": None, "NaT": None})

    # 5. Export clean GeoPackage (WGS84 + TUREF TM30 EPSG:5254)
    gdf.to_file(OUTPUT_GPKG, layer="parcels_wgs84", driver="GPKG")

    gdf_tm30 = gdf.to_crs("EPSG:5254")
    gdf_tm30.to_file(OUTPUT_GPKG, layer="parcels_tm30_metric", driver="GPKG")

    # Export Shapefile (field names truncated to 10 chars by driver)
    gdf.to_file(OUTPUT_SHP, encoding="utf-8")

    print("\n[SUCCESS] GIS files exported:")
    print(f"  - GeoPackage (QGIS recommended): {OUTPUT_GPKG}")
    print(f"  - Shapefile: {OUTPUT_SHP}")


if __name__ == "__main__":
    main()
