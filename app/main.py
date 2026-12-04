"""App entry point: run with  streamlit run main.py
One story in four steps: what's wrong with the data -> the honest answer -> where the next fans are -> try your own file."""
import os, streamlit as st

st.set_page_config(page_title="Viewproof · TV data you can trust", page_icon="◆", layout="wide", initial_sidebar_state="expanded")
st.logo(os.path.join(os.path.dirname(__file__), "static", "logo.svg"), size="large")

pages = {
    "": [st.Page("views/0_Dashboard.py", title="Overview", icon=":material/home:", default=True)],
    "The story": [st.Page("views/1_Understand.py", url_path="traps", title="1 · What's wrong with the data", icon=":material/warning:"),
                  st.Page("views/3_Discover.py", url_path="honest", title="2 · The honest answer", icon=":material/balance:"),
                  st.Page("views/7_Web.py", url_path="fans", title="3 · Where the next fans are", icon=":material/target:"),
                  st.Page("views/2_Add_data.py", url_path="your-data", title="4 · Try your own file", icon=":material/upload:")],
    "More": [st.Page("views/6_Ask.py", url_path="ask", title="Ask a question", icon=":material/forum:")],
}
nav = st.navigation(pages)
with st.sidebar:
    from common import store
    items = store.list_datasets()
    if items:
        st.markdown("<div class='src-h'>Your data</div>" + "".join(
            f"<div class='src'><i></i><span><b>{d['name'][:26]}</b> · {d['rows']:,} rows</span></div>" for d in items), unsafe_allow_html=True)
    st.caption("Demo on synthetic data: invented homes, networks and shows. Built at the Samba TV hackathon, Dec 2026.")
nav.run()
