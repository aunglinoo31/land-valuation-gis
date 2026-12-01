"""Manual listing entry form (runs LOCALLY only, never deployed).

    python -m streamlit run tools/collect_listings.py

You open a listing yourself in the browser, read it, and type the fields here.
Clicking the parcel on the map fills the coordinates. Each row is appended to
data/private/listings_raw.csv (git-ignored). No website is contacted by this tool.
"""
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from src.config import CFG, Paths
from src.parsing import load_study_area, parse_number

st.set_page_config(page_title="Listing entry", layout="wide")
P = Paths().ensure()
F = P.listings_raw
COLS = ["ilan_no", "ilan_tarihi", "url", "latitude", "longitude", "mahalle", "imar_durumu", "area_m2", "fiyat_tl",
        "emsal", "gabari", "tapu_durumu", "kimden", "collected_on", "collected_by", "notes"]
IMAR = ["Konut", "Ticari", "Ticari + Konut", "Villa", "Sanayi", "Depo & Antrepo", "Tarla", "Bağ & Bahçe",
        "Zeytinlik", "Turizm", "Muhtelif", "Belirtilmemiş"]
TAPU = ["Müstakil Parsel", "Hisseli Tapu", "Tahsis", "Zilliyet", "Kat İrtifakı", "Belirtilmemiş"]

df = pd.read_csv(F, dtype=str) if F.exists() else pd.DataFrame(columns=COLS)
st.title(f"Manual listing entry — {CFG['study_area']['name']}")
st.caption("Do NOT enter seller names or phone numbers. Keep the URL of every listing.")
c = st.columns(4)
c[0].metric("Listings saved", len(df), f"{len(df) - 300:+d} vs 300 target")
if "collected_by" in df and len(df):
    c[1].write(df.collected_by.value_counts())

left, right = st.columns([1, 1])
with right:
    st.markdown("**Click the parcel centre on the map**")
    a = load_study_area(P)
    pt = st.session_state.get("pt")
    m = folium.Map(location=pt or [a.centroid.y, a.centroid.x], zoom_start=16 if pt else 13)
    folium.TileLayer("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
                     attr="Esri", name="Satellite").add_to(m)
    folium.GeoJson(a.__geo_interface__, style_function=lambda _: {"fill": False, "color": "yellow"}).add_to(m)
    for r in df.itertuples():
        try:
            folium.CircleMarker([float(r.latitude), float(r.longitude)], radius=3, color="cyan").add_to(m)
        except (TypeError, ValueError):
            pass
    if pt:
        folium.Marker(pt, icon=folium.Icon(color="red")).add_to(m)
    folium.LayerControl().add_to(m)
    out = st_folium(m, height=560, use_container_width=True, returned_objects=["last_clicked"])
    if out and out.get("last_clicked"):
        new = [round(out["last_clicked"]["lat"], 6), round(out["last_clicked"]["lng"], 6)]
        if new != pt:
            st.session_state.pt = new
            st.rerun()

with left:
    with st.form("entry", clear_on_submit=True):
        who = st.text_input("Collected by (member name)", st.session_state.get("who", ""))
        url = st.text_input("Listing URL *")
        c1, c2 = st.columns(2)
        ilan_no = c1.text_input("İlan No *")
        ilan_tarihi = c2.date_input("İlan Tarihi *", date.today())
        pt = st.session_state.get("pt") or [None, None]
        c1, c2 = st.columns(2)
        lat = c1.text_input("Latitude * (map click)", "" if pt[0] is None else str(pt[0]))
        lon = c2.text_input("Longitude * (map click)", "" if pt[1] is None else str(pt[1]))
        mahalle = st.text_input("Mahalle")
        c1, c2 = st.columns(2)
        imar = c1.selectbox("İmar Durumu *", IMAR)
        tapu = c2.selectbox("Tapu Durumu", TAPU)
        c1, c2 = st.columns(2)
        area = c1.text_input("m² *")
        fiyat = c2.text_input("Fiyat (TL) *")
        c1, c2, c3 = st.columns(3)
        emsal = c1.text_input("Kaks (Emsal)", "Belirtilmemiş")
        gabari = c2.text_input("Gabari", "Belirtilmemiş")
        kimden = c3.selectbox("Kimden", ["Sahibinden", "Emlak Ofisinden", "İnşaat Firmasından", "Bankadan"])
        notes = st.text_input("Notes (e.g. 'approximate location')")
        ok = st.form_submit_button("Save listing", type="primary")
    if ok:
        errs = []
        if not url.startswith("http"):
            errs.append("URL is required")
        if not ilan_no.strip():
            errs.append("İlan No is required")
        elif ilan_no.strip() in set(df.ilan_no.astype(str)):
            errs.append(f"İlan No {ilan_no} is already saved (duplicate)")
        if not (parse_number(area) > 0 and parse_number(fiyat) > 0):
            errs.append("m² and Fiyat must be positive numbers")
        try:
            from shapely.geometry import Point
            if not load_study_area(P).covers(Point(float(lon), float(lat))):
                errs.append("The point is outside the study area")
        except ValueError:
            errs.append("Click the parcel on the map (coordinates missing)")
        if errs:
            for e in errs:
                st.error(e)
        else:
            row = dict(zip(COLS, [ilan_no.strip(), str(ilan_tarihi), url.strip(), lat, lon, mahalle, imar, area,
                                  fiyat, emsal, gabari, tapu, kimden, str(date.today()), who, notes]))
            pd.concat([df, pd.DataFrame([row])], ignore_index=True).to_csv(F, index=False, encoding="utf-8")
            st.session_state.who = who
            st.session_state.pop("pt", None)
            st.success(f"Saved {ilan_no} ({len(df) + 1} listings)")
            st.rerun()

st.dataframe(df.tail(15), hide_index=True)
