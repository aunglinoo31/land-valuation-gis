"""Entry point:  streamlit run app/streamlit_app.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st  # noqa: E402

st.set_page_config(page_title="Land Parcel Valuation DSS", page_icon="🗺️", layout="wide")

from common import PROJ, disclaimer, header  # noqa: E402

V = Path(__file__).resolve().parent / "views"
pages = [
    st.Page(V / "map_view.py", title="Valuation map", icon="🗺️", default=True),
    st.Page(V / "fair_price.py", title="Fair-price check", icon="⚖️"),
    st.Page(V / "search.py", title="Search listings", icon="🔎"),
    st.Page(V / "scenarios.py", title="Scenarios", icon="🧪"),
    st.Page(V / "price_index.py", title="Land price index", icon="📈"),
    st.Page(V / "update.py", title="Upload & model update", icon="⬆️"),
    st.Page(V / "downloads.py", title="Downloads", icon="⬇️"),
    st.Page(V / "about.py", title="Model & method", icon="📘"),
]
pg = st.navigation(pages)

header()                       # project title, all members and the supervisor on EVERY page
st.sidebar.markdown(f"**{PROJ['title']}**  \nSupervisor: {PROJ['supervisor']}  \n"
                    + "  \n".join(m["name"] for m in PROJ["members"]))
pg.run()
st.divider()
disclaimer()
