from modules.plant_visualization import (
    create_plant_model,
    display_point_cloud
)

import streamlit as st


st.set_page_config(
    page_title="Industrial Plant Verification",
    layout="wide"
)

st.title("Industrial Plant Verification Dashboard")

st.subheader("3D Reference Plant Model")

# Display reference plant model
plant_fig = create_plant_model()

st.plotly_chart(
    plant_fig,
    use_container_width=True
)

st.success("Reference plant model loaded successfully.")

st.subheader("Point Cloud Viewer")

# No actual CSIT 1 data connected yet
st.info(
    "Waiting for actual point-cloud data from CSIT 1."
)

# Empty viewer until CSIT 1 provides data
point_fig = display_point_cloud(None)

st.plotly_chart(
    point_fig,
    use_container_width=True
)