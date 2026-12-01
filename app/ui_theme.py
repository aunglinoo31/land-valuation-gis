"""Interface layout (v2): plain header, summary metrics, sidebar credits and disclaimer.
Uses Streamlit's own components; colours come from the theme (primaryColor)."""
import numpy as np
import streamlit as st

from common import CFG, P, PROJ, listings, registry

# only hides Streamlit's developer menu/footer and tightens the top margin
CSS = """
<style>
#MainMenu, footer, [data-testid="stToolbar"] { display: none !important; }
.block-container { padding-top: 4.5rem; max-width: 1450px; }
</style>
"""


def apply_css():
    st.markdown(CSS, unsafe_allow_html=True)


def header():
    sa = CFG["study_area"]
    members = " · ".join(f"**{m['name']}** ({m['number']})" for m in PROJ["members"])
    st.markdown(f"#### {PROJ['title']}")
    st.markdown(f"Group members: {members}  \nSupervisor: **{PROJ['supervisor']}**")
    st.caption(f"{PROJ['course']} · Study area: {sa['name']}, {sa['province']}")
    if P.is_demo():
        st.error("Demo mode: synthetic data, not real listings.")
    st.divider()


def kpis():
    reg = registry()
    act = next((e for e in reg["versions"] if e["version"] == reg["active"]), None)
    if not act:
        return
    df = listings()
    c = st.columns(4)
    c[0].metric("Listings", f"{len(df):,}", border=True,
                help=f"Collected {CFG['collection']['start']} to {CFG['collection']['end']}")
    c[1].metric("Median asking price", f"{np.median(df.unit_tl_m2):,.0f} TL/m²", border=True)
    c[2].metric("Map median (index = 100)", f"{act.get('grid_median_tl_m2', np.nan):,.0f} TL/m²", border=True,
                help=f"{CFG['features']['grid_res_m']} m grid, {act.get('grid_cells', 0):,} cells")
    c[3].metric(f"Model {act['version']} ({act['model']})", f"R² {act['R2']:.2f}", border=True,
                help=f"Spatial block CV. RMSE {act['RMSE']:,.0f} TL/m². Trained {act['created']}")


def sidebar_info():
    st.sidebar.divider()
    st.sidebar.caption("  \n".join(f"{m['name']} ({m['number']})" for m in PROJ["members"])
                       + f"  \nSupervisor: {PROJ['supervisor']}  \n{PROJ['course']}")


def footer():
    st.divider()
    st.warning("Guidance only. The values are model estimates and are not an official appraisal by a licensed "
               "valuation expert (SPK lisanslı değerleme uzmanı). Do not use them as the sole basis for buying, "
               "taxation or expropriation decisions.")
