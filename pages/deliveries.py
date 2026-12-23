import os

import streamlit as st, pandas as pd
from data_processing.validation import validate_delivery_csv, normalize
from data_processing.datasets import create_dataset, save_locations, list_datasets, load_dataset
from auth.auth import log_activity
from ui.styles import kpi, page_header, section_title, empty_state

TEMPLATE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "sample_delivery_template.csv"
)


def _summary(df):
    """Three small KPI cards describing a dataset."""
    weight = pd.to_numeric(df.get("package_weight"), errors="coerce").fillna(0).sum() if "package_weight" in df.columns else 0
    cities = df["city"].nunique() if "city" in df.columns else "—"
    c1, c2, c3 = st.columns(3)
    with c1:
        kpi("Locations", len(df), "pin")
    with c2:
        kpi("Total package weight", f"{weight:,.1f} kg", "truck", None, "amber")
    with c3:
        kpi("Cities", cities, "map", None, "blue")


def render_deliveries():
    page_header(
        "DELIVERY DATA",
        "Delivery locations",
        "Upload a delivery CSV or work with a dataset that is already saved in MySQL."
    )

    a, b = st.tabs(["Upload your CSV", "Use existing database"])

    with a:
        section_title("Upload a dataset", "Required columns: delivery_id, location_name, address, latitude, longitude", step=1)

        up = st.file_uploader("CSV file", type=["csv"], label_visibility="collapsed")

        try:
            with open(TEMPLATE_PATH, "rb") as f:
                st.download_button("Download CSV template", f.read(), "sample_delivery_template.csv", "text/csv")
        except OSError:
            pass

        if up:
            df = pd.read_csv(up)
            errors = validate_delivery_csv(df)
            if errors:
                for e in errors:
                    st.error(e)
            else:
                section_title("Review & save", "The file passed validation.", step=2)
                st.success(f"Validated {len(df)} delivery locations.")
                _summary(df)
                st.dataframe(df, use_container_width=True, hide_index=True)
                if st.button("Save dataset to MySQL", type="primary"):
                    try:
                        did = create_dataset(up.name, "UPLOAD", st.session_state.user["id"], "User-uploaded delivery dataset")
                        save_locations(normalize(df), did)
                        log_activity("UPLOAD", up.name)
                        st.success("Dataset saved to MySQL.")
                    except Exception as ex:
                        st.error(f"Could not save dataset: {ex}")

    with b:
        try:
            ds = list_datasets()
        except Exception:
            ds = []

        if not ds:
            empty_state(
                "No saved datasets yet",
                "Upload a CSV in the first tab and save it. It will then appear here.",
                "database"
            )
        else:
            labels = {f"{d['name']} • {d['location_count']} locations": d['id'] for d in ds}
            sel = st.selectbox("Select dataset", list(labels))
            df = load_dataset(labels[sel])
            _summary(df)
            st.dataframe(df, use_container_width=True, hide_index=True)
