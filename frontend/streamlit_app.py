import streamlit as st
import requests
import json
import pandas as pd
import plotly.io as pio

BACKEND_URL = "http://localhost:5000"

st.set_page_config(layout="wide", page_title="Supply Chain AI Copilot")
st.title("Supply Chain AI Copilot")

# sidebar
st.sidebar.header("Dataset")
uploaded = st.sidebar.file_uploader("Upload CSV", type=["csv"])
if uploaded:
    with st.spinner("Uploading and processing"):
        files = {"file": uploaded}
        resp = requests.post(f"{BACKEND_URL}/upload", files=files)
        if resp.ok:
            st.sidebar.success("Uploaded and processed")
        else:
            st.sidebar.error(f"Upload error: {resp.text}")

# dashboard
resp = requests.get(f"{BACKEND_URL}/dashboard")
if not resp.ok:
    st.warning("No dataset loaded. Upload a CSV in the sidebar to get started.")
else:
    summary = resp.json()
    col1, col2, col3 = st.columns(3)
    col1.metric("Total orders", summary.get("total_orders", "—"))
    col2.metric("Avg delay (days)", summary.get("average_delay_days", "—"))
    col3.metric("Delayed orders %", f"{summary.get('delayed_order_percentage', '—')}%")

    st.markdown("### Warehouse metrics")
    if summary.get("warehouse_metrics"):
        w_df = pd.DataFrame.from_dict(summary["warehouse_metrics"], orient="index")
        w_df.index.name = "Warehouse"
        st.dataframe(w_df.reset_index())
    else:
        st.write("No warehouse column found in dataset.")

    st.markdown("### Product metrics")
    if summary.get("product_metrics"):
        p_df = pd.DataFrame.from_dict(summary["product_metrics"], orient="index")
        p_df.index.name = "Product"
        st.dataframe(p_df.reset_index())
    else:
        st.write("No product column found in dataset.")


    st.markdown("## Charts")
    
    def render_chart(endpoint, error_msg):
        req = requests.get(f"{BACKEND_URL}/charts/{endpoint}")
        if req.ok:
            fig = pio.from_json(json.dumps(req.json()))
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.write(error_msg)

    render_chart("delay_per_warehouse", "Delay per warehouse chart not available.")
    render_chart("delayed_orders", "Delayed orders chart not available.")
    render_chart("delay_distribution", "Delay distribution not available.")

# Chat interface
st.markdown("---")
st.header("Ask the AI Copilot")
question = st.text_input("Ask a question about the uploaded dataset")

if st.button("Ask") and question:
    with st.spinner("Getting answer"):
        resp = requests.post(f"{BACKEND_URL}/ask", json={"question": question})
        if resp.ok:
            data = resp.json()
            st.markdown("### Answer")
            # langchain handles the formatting, including markdown tables
            st.markdown(data.get("answer")) 
        else:
            st.error(f"Error: {resp.text}")