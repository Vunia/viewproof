"""App entry point: run with  streamlit run main.py"""
import os, streamlit as st

st.set_page_config(page_title="Viewproof · TV data you can trust", page_icon="◆", layout="wide", initial_sidebar_state="expanded")
st.logo(os.path.join(os.path.dirname(__file__), "static", "logo.svg"), size="large")

pages = {
    "": [st.Page("views/0_Dashboard.py", title="Dashboard", icon=":material/space_dashboard:", default=True)],
    "Analyse": [st.Page("views/7_Web.py", url_path="audience-web", title="Audience web", icon=":material/hub:"),
                st.Page("views/3_Discover.py", url_path="insights", title="Insights", icon=":material/insights:"),
                st.Page("views/5_Explore.py", url_path="explore", title="Explore", icon=":material/travel_explore:"),
                st.Page("views/4_Simulator.py", url_path="planner", title="Planner", icon=":material/tune:"),
                st.Page("views/6_Ask.py", url_path="ask", title="Ask", icon=":material/forum:")],
    "Data": [st.Page("views/1_Understand.py", url_path="data-health", title="Data health", icon=":material/health_and_safety:"),
             st.Page("views/2_Add_data.py", url_path="add-data", title="Add data", icon=":material/upload_file:")],
}
nav = st.navigation(pages)
with st.sidebar:
    from common import store
    items = store.list_datasets()
    from common.ui import kpis
    try:
        _homes = f"{kpis()['homes_total']:,} homes"
    except Exception:
        _homes = "not built yet"
    st.markdown(f"<div class='src-h'>Data sources</div><div class='src'><i></i><span><b>Demo panel</b> · {_homes}</span></div>"
                + "".join(f"<div class='src'><i></i><span><b>{d['name'][:26]}</b> · {d['rows']:,} rows · {d['added_at'][11:16]}</span></div>" for d in items),
                unsafe_allow_html=True)
    st.caption("All data in this demo is synthetic: invented homes, networks and shows.")
nav.run()
