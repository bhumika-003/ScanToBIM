import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

from modules.mock_data import (
    detected_objects,
    pid_components,
    pid_connections,
    detected_connections,
    previous_model_objects
)
from modules.plant_visualization import create_plant_model


# =========================================================
# 1. PAGE CONFIGURATION AND PROFESSIONAL DESIGN
# =========================================================

st.set_page_config(
    page_title="Intelligent Industrial Scan-to-CAD/BIM System",
    page_icon="🏭",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #0b1220;
    color: #e5e7eb;
}
h1, h2, h3 {
    color: #f8fafc !important;
    font-weight: 700;
}
p, label {
    color: #cbd5e1;
}
[data-testid="stMetric"] {
    background-color: #172338;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #293b55;
}
[data-testid="stMetricValue"] {
    color: #38bdf8;
    font-weight: bold;
}
[data-testid="stSidebar"] {
    background-color: #111c2e;
}
.stButton > button {
    border-radius: 8px;
    border: 1px solid #38bdf8;
    background-color: #172338;
    color: white;
    font-weight: 600;
}
.stButton > button:hover {
    background-color: #075985;
    color: white;
    border-color: #38bdf8;
}
[data-testid="stDataFrame"] {
    border: 1px solid #293b55;
    border-radius: 10px;
}
hr {
    border-color: #293b55;
}
.stDownloadButton > button {
    background-color: #075985;
    color: white;
    border-radius: 8px;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# 2. SESSION STATE
# =========================================================

if "edited_objects" not in st.session_state:
    st.session_state.edited_objects = [
        obj.copy() for obj in detected_objects
    ]

if "decisions" not in st.session_state:
    st.session_state.decisions = {
        obj["id"]: obj.get("status", "Pending")
        for obj in detected_objects
    }

objects = st.session_state.edited_objects


# =========================================================
# 3. HELPER FUNCTIONS
# =========================================================

def get_object_dataframe():
    """Create a table from the current object data."""
    rows = []

    for obj in objects:
        rows.append({
            "Object ID": obj["id"],
            "Object Type": obj["type"],
            "Classification (%)": obj["classification"],
            "Fit Quality (%)": obj["fit_quality"],
            "Scanner Coverage (%)": obj["scanner_coverage"],
            "Boundary Proximity (%)": obj["boundary_proximity"],
            "Decision": st.session_state.decisions.get(
                obj["id"], "Pending"
            )
        })

    return pd.DataFrame(rows)


def get_priority(obj):
    """Calculate rescan priority from coverage and boundary values."""
    coverage = obj["scanner_coverage"]
    boundary = obj["boundary_proximity"]

    if coverage < 50 or boundary > 70:
        return "High"
    elif coverage < 70 or boundary > 50:
        return "Medium"
    return "Low"


def get_rescan_reason(obj):
    reasons = []

    if obj["scanner_coverage"] < 70:
        reasons.append("Low scanner coverage")

    if obj["boundary_proximity"] > 50:
        reasons.append("Boundary proximity risk")

    if not reasons:
        return "No major rescan issue detected"

    return ", ".join(reasons)


def get_viewpoint(obj):
    """Generate a simulated viewpoint suggestion."""
    coverage = obj["scanner_coverage"]
    boundary = obj["boundary_proximity"]

    if coverage < 50:
        return "Capture from opposite side"

    if boundary > 70:
        return "Capture from a wider angle"

    if coverage < 70:
        return "Capture from an elevated angle"

    if boundary > 50:
        return "Capture from a side angle"

    return "No additional scan required"


def make_csv(dataframe):
    return dataframe.to_csv(index=False).encode("utf-8")


# =========================================================
# 4. SIDEBAR NAVIGATION
# =========================================================

st.sidebar.title("🏭 Scan-to-BIM")
st.sidebar.caption("CSIT 3 | Verification Dashboard")

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Plant Visualization",
        "Detected Objects",
        "Trust Analysis",
        "Engineer Decisions",
        "Verification Report",
        "Visual Analytics",
        "Rescan Recommendations",
        "P&ID Verification",
        "Change Detection"
    ]
)

st.sidebar.divider()
st.sidebar.info(
    "Prototype mode: all displayed plant data is simulated."
)


# =========================================================
# 5. OVERVIEW
# =========================================================

if page == "Overview":

    st.title("Intelligent Industrial Scan-to-CAD/BIM System")
    st.write(
        "An explainable verification dashboard for industrial "
        "scan-to-BIM conversion."
    )

    total_objects = len(objects)
    accepted = sum(
        1 for obj in objects
        if st.session_state.decisions.get(obj["id"]) == "Accepted"
    )
    rejected = sum(
        1 for obj in objects
        if st.session_state.decisions.get(obj["id"]) == "Rejected"
    )
    pending = total_objects - accepted - rejected

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Detected Objects", total_objects)
    col2.metric("Accepted", accepted)
    col3.metric("Rejected", rejected)
    col4.metric("Pending", pending)

    st.divider()

    st.subheader("System Workflow")

    st.markdown("""
    **Simulated Plant Data** → **Object Detection** →  
    **Trust Signal Analysis** → **Engineer Verification** →  
    **P&ID Verification** → **Rescan Recommendation** →  
    **Change Detection & Reports**
    """)

    st.subheader("Detected Asset Summary")
    st.dataframe(
        get_object_dataframe(),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        "Prototype results are generated from mock data, "
        "not from a real laser scan."
    )


# =========================================================
# 6. PLANT VISUALIZATION
# =========================================================

elif page == "Plant Visualization":

    st.title("3D Plant Visualization")
    st.write(
        "Visual representation of the simulated industrial plant."
    )

    try:
        plant_figure = create_plant_model()

        if plant_figure is not None:
            st.plotly_chart(
                plant_figure,
                use_container_width=True
            )
        else:
            st.warning(
                "The plant visualization function did not return a figure."
            )

    except Exception as error:
        st.error("Unable to display the plant model.")
        st.code(str(error))

    st.info(
        "This is a simulated plant visualization for the CSIT 3 demo."
    )


# =========================================================
# 7. DETECTED OBJECTS
# =========================================================

elif page == "Detected Objects":

    st.title("Detected Industrial Objects")
    st.write("Review the objects identified in the simulated plant.")

    st.dataframe(
        get_object_dataframe(),
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Object Details")

    selected_id = st.selectbox(
        "Select an object",
        [obj["id"] for obj in objects]
    )

    selected_obj = next(
        obj for obj in objects if obj["id"] == selected_id
    )

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Object ID", selected_obj["id"])
        st.metric("Object Type", selected_obj["type"])
        st.metric(
            "Classification",
            f'{selected_obj["classification"]}%'
        )

    with col2:
        st.metric(
            "Fit Quality",
            f'{selected_obj["fit_quality"]}%'
        )
        st.metric(
            "Scanner Coverage",
            f'{selected_obj["scanner_coverage"]}%'
        )
        st.metric(
            "Boundary Proximity",
            f'{selected_obj["boundary_proximity"]}%'
        )


# =========================================================
# 8. TRUST ANALYSIS
# =========================================================

elif page == "Trust Analysis":

    st.title("Explainable Trust Signal Analysis")

    st.write(
        "Each detected object is evaluated using four separate "
        "signals instead of one combined confidence score."
    )

    selected_id = st.selectbox(
        "Choose object",
        [obj["id"] for obj in objects],
        key="trust_object"
    )

    obj = next(
        item for item in objects if item["id"] == selected_id
    )

    trust_data = pd.DataFrame({
        "Trust Signal": [
            "Classification Certainty",
            "Geometric Fit Quality",
            "Scanner Coverage",
            "Boundary Proximity"
        ],
        "Value": [
            obj["classification"],
            obj["fit_quality"],
            obj["scanner_coverage"],
            obj["boundary_proximity"]
        ]
    })

    fig = px.bar(
        trust_data,
        x="Trust Signal",
        y="Value",
        text="Value",
        range_y=[0, 100],
        title=f"Trust Signals - {selected_id}"
    )

    fig.update_layout(
        paper_bgcolor="#0b1220",
        plot_bgcolor="#0b1220",
        font_color="white"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Signal Explanation")

    st.write(
        f'**Classification certainty:** {obj["classification"]}%'
    )
    st.write(
        f'**Geometric fit quality:** {obj["fit_quality"]}%'
    )
    st.write(
        f'**Scanner coverage:** {obj["scanner_coverage"]}%'
    )
    st.write(
        f'**Boundary proximity:** {obj["boundary_proximity"]}%'
    )

    if (
        obj["scanner_coverage"] < 50
        or obj["boundary_proximity"] > 70
    ):
        st.warning(
            "Manual verification or an additional scan is recommended."
        )
    elif (
        obj["scanner_coverage"] < 70
        or obj["boundary_proximity"] > 50
    ):
        st.info(
            "Review this object before final approval."
        )
    else:
        st.success(
            "The current trust signals indicate a lower verification risk."
        )


# =========================================================
# 9. ENGINEER DECISIONS
# =========================================================

elif page == "Engineer Decisions":

    st.title("Engineer-in-the-Loop Verification")

    st.write(
        "The engineer can accept, edit, or reject each detected object."
    )

    selected_id = st.selectbox(
        "Select object to review",
        [obj["id"] for obj in objects],
        key="decision_object"
    )

    obj = next(
        item for item in objects if item["id"] == selected_id
    )

    st.subheader(f"Reviewing {selected_id}")

    st.write(f"Current type: **{obj['type']}**")
    st.write(
        "Current decision: **"
        + st.session_state.decisions.get(selected_id, "Pending")
        + "**"
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("Accept Object", use_container_width=True):
            st.session_state.decisions[selected_id] = "Accepted"
            st.success(f"{selected_id} accepted.")
            st.rerun()

    with col2:
        if st.button("Reject Object", use_container_width=True):
            st.session_state.decisions[selected_id] = "Rejected"
            st.warning(f"{selected_id} rejected.")
            st.rerun()

    with col3:
        if st.button("Reset Decision", use_container_width=True):
            st.session_state.decisions[selected_id] = "Pending"
            st.info(f"{selected_id} reset to Pending.")
            st.rerun()

    st.divider()
    st.subheader("Edit Object Information")

    with st.form("edit_object_form"):

        new_type = st.text_input(
            "Object Type",
            value=obj["type"]
        )

        new_classification = st.slider(
            "Classification Certainty",
            0,
            100,
            int(obj["classification"])
        )

        new_fit = st.slider(
            "Geometric Fit Quality",
            0,
            100,
            int(obj["fit_quality"])
        )

        new_coverage = st.slider(
            "Scanner Coverage",
            0,
            100,
            int(obj["scanner_coverage"])
        )

        new_boundary = st.slider(
            "Boundary Proximity",
            0,
            100,
            int(obj["boundary_proximity"])
        )

        save_changes = st.form_submit_button("Save Edited Object")

        if save_changes:
            obj["type"] = new_type
            obj["classification"] = new_classification
            obj["fit_quality"] = new_fit
            obj["scanner_coverage"] = new_coverage
            obj["boundary_proximity"] = new_boundary

            st.success("Object information updated.")
            st.rerun()

    st.divider()
    st.subheader("All Engineer Decisions")

    decision_data = pd.DataFrame([
        {
            "Object ID": item["id"],
            "Decision": st.session_state.decisions.get(
                item["id"], "Pending"
            )
        }
        for item in objects
    ])

    st.dataframe(
        decision_data,
        use_container_width=True,
        hide_index=True
    )


# =========================================================
# 10. VERIFICATION REPORT
# =========================================================

elif page == "Verification Report":

    st.title("Verification Report")

    report_df = get_object_dataframe()

    total = len(report_df)
    accepted = (report_df["Decision"] == "Accepted").sum()
    rejected = (report_df["Decision"] == "Rejected").sum()
    pending = (report_df["Decision"] == "Pending").sum()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Objects", total)
    col2.metric("Accepted", int(accepted))
    col3.metric("Rejected", int(rejected))
    col4.metric("Pending", int(pending))

    st.subheader("Detailed Verification Report")

    st.dataframe(
        report_df,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download Verification Report (CSV)",
        data=make_csv(report_df),
        file_name="verification_report.csv",
        mime="text/csv"
    )

    st.caption(
        "Report generated from the current simulated dashboard session."
    )


# =========================================================
# 11. VISUAL ANALYTICS
# =========================================================

elif page == "Visual Analytics":

    st.title("Visual Analytics")

    df = get_object_dataframe()

    st.subheader("1. Object Classification Distribution")

    type_counts = df["Object Type"].value_counts().reset_index()
    type_counts.columns = ["Object Type", "Count"]

    fig1 = px.pie(
        type_counts,
        names="Object Type",
        values="Count",
        title="Detected Object Types"
    )

    fig1.update_layout(
        paper_bgcolor="#0b1220",
        font_color="white"
    )

    st.plotly_chart(fig1, use_container_width=True)

    st.subheader("2. Engineer Decision Analytics")

    decision_counts = df["Decision"].value_counts().reset_index()
    decision_counts.columns = ["Decision", "Count"]

    fig2 = px.bar(
        decision_counts,
        x="Decision",
        y="Count",
        text="Count",
        title="Engineer Decisions"
    )

    fig2.update_layout(
        paper_bgcolor="#0b1220",
        plot_bgcolor="#0b1220",
        font_color="white"
    )

    st.plotly_chart(fig2, use_container_width=True)

    st.subheader("3. Trust Signal Comparison")

    trust_df = df.melt(
        id_vars=["Object ID"],
        value_vars=[
            "Classification (%)",
            "Fit Quality (%)",
            "Scanner Coverage (%)",
            "Boundary Proximity (%)"
        ],
        var_name="Trust Signal",
        value_name="Value"
    )

    fig3 = px.bar(
        trust_df,
        x="Object ID",
        y="Value",
        color="Trust Signal",
        barmode="group",
        range_y=[0, 100],
        title="Object-wise Trust Signal Comparison"
    )

    fig3.update_layout(
        paper_bgcolor="#0b1220",
        plot_bgcolor="#0b1220",
        font_color="white"
    )

    st.plotly_chart(fig3, use_container_width=True)

    st.subheader("4. Average Trust Signal Values")

    metric_cols = st.columns(3)

    metric_cols[0].metric(
        "Average Classification",
        f'{df["Classification (%)"].mean():.1f}%'
    )

    metric_cols[1].metric(
        "Average Fit Quality",
        f'{df["Fit Quality (%)"].mean():.1f}%'
    )

    metric_cols[2].metric(
        "Average Scanner Coverage",
        f'{df["Scanner Coverage (%)"].mean():.1f}%'
    )


# =========================================================
# 12. INTELLIGENT RESCAN RECOMMENDATIONS
# =========================================================

elif page == "Rescan Recommendations":

    st.title("Intelligent Rescan Recommendations")

    st.write(
        "The system identifies objects that may need additional "
        "scan coverage or a better viewing angle."
    )

    rescan_rows = []

    for obj in objects:
        rescan_rows.append({
            "Object ID": obj["id"],
            "Object Type": obj["type"],
            "Scanner Coverage (%)": obj["scanner_coverage"],
            "Boundary Proximity (%)": obj["boundary_proximity"],
            "Priority": get_priority(obj),
            "Reason": get_rescan_reason(obj),
            "Suggested Viewpoint": get_viewpoint(obj)
        })

    rescan_df = pd.DataFrame(rescan_rows)

    high_count = (rescan_df["Priority"] == "High").sum()
    medium_count = (rescan_df["Priority"] == "Medium").sum()
    low_count = (rescan_df["Priority"] == "Low").sum()

    col1, col2, col3 = st.columns(3)

    col1.metric("High Priority", int(high_count))
    col2.metric("Medium Priority", int(medium_count))
    col3.metric("Low Priority", int(low_count))

    st.subheader("Rescan Analysis")

    st.dataframe(
        rescan_df,
        use_container_width=True,
        hide_index=True
    )

    if high_count > 0:
        st.warning(
            f"{high_count} object(s) have high rescan priority."
        )

    st.download_button(
        "Download Rescan Recommendations (CSV)",
        data=make_csv(rescan_df),
        file_name="rescan_recommendations.csv",
        mime="text/csv"
    )

    st.caption(
        "Recommendations are rule-based prototype suggestions, "
        "not actual scanner navigation instructions."
    )


# =========================================================
# 13. P&ID VERIFICATION
# =========================================================

elif page == "P&ID Verification":

    st.title("P&ID Connection Verification")

    st.write(
        "Compare simulated P&ID components and connections "
        "with the detected plant objects."
    )

    detected_ids = {obj["id"] for obj in objects}
    expected_ids = {item["id"] for item in pid_components}

    matched_components = expected_ids.intersection(detected_ids)
    missing_components = expected_ids - detected_ids

    st.subheader("Component Matching")

    component_rows = []

    for component in pid_components:
        component_id = component["id"]

        component_rows.append({
            "Component ID": component_id,
            "Component Type": component["type"],
            "Status": (
                "Matched"
                if component_id in detected_ids
                else "Missing"
            )
        })

    component_df = pd.DataFrame(component_rows)

    st.dataframe(
        component_df,
        use_container_width=True,
        hide_index=True
    )

    st.metric(
        "Matched Components",
        f"{len(matched_components)}/{len(pid_components)}"
    )

    st.divider()
    st.subheader("Connection Verification")

    detected_connection_set = {
        tuple(connection) for connection in detected_connections
    }

    connection_rows = []
    matched_connections = 0

    for connection in pid_connections:
        connection = tuple(connection)

        is_matched = connection in detected_connection_set
        if is_matched:
            matched_connections += 1

        connection_rows.append({
            "From": connection[0],
            "To": connection[1],
            "Status": "Matched" if is_matched else "Missing"
        })

    connection_df = pd.DataFrame(connection_rows)

    st.dataframe(
        connection_df,
        use_container_width=True,
        hide_index=True
    )

    total_checks = len(pid_components) + len(pid_connections)
    successful_checks = len(matched_components) + matched_connections
    verification_percentage = (
        successful_checks / total_checks * 100
        if total_checks > 0 else 0
    )

    st.subheader("Overall P&ID Verification")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Matched Connections",
        f"{matched_connections}/{len(pid_connections)}"
    )

    col2.metric(
        "Missing Components",
        len(missing_components)
    )

    col3.metric(
        "Verification Percentage",
        f"{verification_percentage:.1f}%"
    )

    st.progress(verification_percentage / 100)

    st.download_button(
        "Download Component Report",
        data=make_csv(component_df),
        file_name="pid_component_report.csv",
        mime="text/csv"
    )

    st.download_button(
        "Download Connection Report",
        data=make_csv(connection_df),
        file_name="pid_connection_report.csv",
        mime="text/csv"
    )

    st.caption(
        "This prototype compares against simulated P&ID data. "
        "It does not yet read or interpret an actual P&ID drawing."
    )


# =========================================================
# 14. PLANT MODEL CHANGE DETECTION
# =========================================================

elif page == "Change Detection":

    st.title("Plant Model Change Detection")

    st.write(
        "Compare the previous simulated plant model with the "
        "current dashboard model."
    )
    previous_map = {
        item["id"]: item
        for item in previous_model_objects
    }

    current_map = {
        item["id"]: item
        for item in objects
    }

    previous_ids = set(previous_map.keys())
    current_ids = set(current_map.keys())

    added_ids = current_ids - previous_ids
    removed_ids = previous_ids - current_ids
    common_ids = current_ids.intersection(previous_ids)

    modified_ids = []
    unchanged_ids = []

    fields_to_compare = [
        "type",
        "classification",
        "fit_quality",
        "scanner_coverage",
        "boundary_proximity"
    ]

    change_rows = []

    for object_id in sorted(common_ids):

        old_obj = previous_map[object_id]
        new_obj = current_map[object_id]

        changed_fields = []

        for field in fields_to_compare:
            if old_obj.get(field) != new_obj.get(field):
                changed_fields.append(field)

        if changed_fields:
            modified_ids.append(object_id)

            change_rows.append({
                "Object ID": object_id,
                "Change Type": "Modified",
                "Details": ", ".join(changed_fields)
            })

        else:
            unchanged_ids.append(object_id)

            change_rows.append({
                "Object ID": object_id,
                "Change Type": "Unchanged",
                "Details": "No change detected"
            })

    for object_id in sorted(added_ids):
        change_rows.append({
            "Object ID": object_id,
            "Change Type": "Added",
            "Details": "New object in current model"
        })

    for object_id in sorted(removed_ids):
        change_rows.append({
            "Object ID": object_id,
            "Change Type": "Removed",
            "Details": "Object not found in current model"
        })

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Added", len(added_ids))
    col2.metric("Removed", len(removed_ids))
    col3.metric("Modified", len(modified_ids))
    col4.metric("Unchanged", len(unchanged_ids))

    st.divider()
    st.subheader("Change Detection Results")

    change_df = pd.DataFrame(change_rows)

    if not change_df.empty:
        st.dataframe(
            change_df,
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No objects available for comparison.")

    st.subheader("Change Distribution")

    chart_data = pd.DataFrame({
        "Change Type": [
            "Added",
            "Removed",
            "Modified",
            "Unchanged"
        ],
        "Count": [
            len(added_ids),
            len(removed_ids),
            len(modified_ids),
            len(unchanged_ids)
        ]
    })

    fig = px.bar(
        chart_data,
        x="Change Type",
        y="Count",
        text="Count",
        title="Plant Model Change Summary"
    )

    fig.update_layout(
        paper_bgcolor="#0b1220",
        plot_bgcolor="#0b1220",
        font_color="white"
    )

    st.plotly_chart(fig, use_container_width=True)

    st.download_button(
        "Download Change Detection Report (CSV)",
        data=make_csv(change_df),
        file_name="plant_change_detection_report.csv",
        mime="text/csv"
    )

    st.caption(
        "This prototype compares object IDs, types, and trust values. "
        "It does not yet calculate geometric differences between "
        "real point clouds or BIM models."
    )


# =========================================================
# 15. FOOTER
# =========================================================

st.divider()

st.caption(
    "Intelligent Industrial Scan-to-CAD/BIM System | "
    "CSIT 3 Verification Dashboard | "
    f"Last refreshed: {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}"
)