"""Entry point:  streamlit run app/streamlit_app.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402

st.set_page_config(page_title="Land Valuation · Serdivan", page_icon="🗺️", layout="wide")

import ui_theme  # noqa: E402

V = Path(__file__).resolve().parent / "views"
pages = {
    "Explore": [
        st.Page(V / "map_view.py", title="Valuation map", icon=":material/map:", default=True),
        st.Page(V / "price_index.py", title="Land price index", icon=":material/insights:"),
    ],
    "Buyers": [
        st.Page(V / "fair_price.py", title="Fair-price check", icon=":material/balance:"),
        st.Page(V / "search.py", title="Search listings", icon=":material/search:"),
    ],
    "Planning": [
        st.Page(V / "scenarios.py", title="Scenarios", icon=":material/science:"),
    ],
    "Data & model": [
        st.Page(V / "update.py", title="Upload & update", icon=":material/upload:"),
        st.Page(V / "downloads.py", title="Downloads", icon=":material/download:"),
        st.Page(V / "about.py", title="Model & method", icon=":material/menu_book:"),
    ],
}
pg = st.navigation(pages)

ui_theme.apply_css()
ui_theme.header()          # project title, all members and the supervisor on EVERY page
ui_theme.kpis()
pg.run()
ui_theme.sidebar_info()   # members + supervisor, at the bottom of the sidebar
ui_theme.footer()
