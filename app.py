"""PC Health Check — local Streamlit entrypoint with sidebar page navigation."""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="PC Health Check",
    page_icon="PC",
    layout="wide",
    initial_sidebar_state="expanded",
)

dashboard = st.Page(
    "views/dashboard.py",
    title="PC Health Check",
    default=True,
)
ram_guide = st.Page(
    "views/ram_guide_page.py",
    title="What is using RAM",
)

pg = st.navigation([dashboard, ram_guide])
pg.run()
