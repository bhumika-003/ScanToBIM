import numpy as np
import plotly.graph_objects as go


# ==========================================
# 1. CREATE CYLINDRICAL COMPONENT
# ==========================================

def create_cylinder(x, y, z, radius, height, color):

    theta = np.linspace(0, 2 * np.pi, 30)
    levels = np.linspace(z, z + height, 12)

    theta_grid, z_grid = np.meshgrid(theta, levels)

    x_grid = x + radius * np.cos(theta_grid)
    y_grid = y + radius * np.sin(theta_grid)

    return go.Surface(
        x=x_grid,
        y=y_grid,
        z=z_grid,
        colorscale=[[0, color], [1, color]],
        showscale=False,
        name="Plant Component"
    )


# ==========================================
# 2. CREATE PIPELINE
# ==========================================

def create_pipe(start, end, color="royalblue", width=9):

    return go.Scatter3d(
        x=[start[0], end[0]],
        y=[start[1], end[1]],
        z=[start[2], end[2]],
        mode="lines",
        line=dict(color=color, width=width),
        name="Pipeline"
    )


# ==========================================
# 3. CREATE 3D REFERENCE PLANT MODEL
# ==========================================

def create_plant_model():

    fig = go.Figure()

    # Storage tank
    fig.add_trace(
        create_cylinder(0, 0, 0, 1.2, 3.5, "silver")
    )

    # Tank top and bottom
    for z in [0, 3.5]:

        theta = np.linspace(0, 2 * np.pi, 50)

        fig.add_trace(go.Scatter3d(
            x=1.2 * np.cos(theta),
            y=1.2 * np.sin(theta),
            z=[z] * len(theta),
            mode="lines",
            line=dict(color="white", width=4),
            showlegend=False
        ))

    # Main pipeline
    fig.add_trace(
        create_pipe((1.2, 0, 2.5), (5, 0, 2.5))
    )

    # Vertical pipeline
    fig.add_trace(
        create_pipe((3, 0, 2.5), (3, 0, 4))
    )

    # Pump body
    fig.add_trace(
        create_cylinder(5, 0, 0.5, 0.7, 1.4, "orange")
    )

    # Valve marker
    fig.add_trace(go.Scatter3d(
        x=[3],
        y=[0],
        z=[2.5],
        mode="markers+text",
        marker=dict(size=11, color="yellow"),
        text=["VALVE-01"],
        textposition="top center",
        name="Valve"
    ))

    fig.update_layout(
        title="Industrial Plant - Reference Model",
        scene=dict(
            xaxis_title="X Position (m)",
            yaxis_title="Y Position (m)",
            zaxis_title="Height (m)",
            aspectmode="data",
            bgcolor="#142333"
        ),
        paper_bgcolor="#142333",
        font=dict(color="white"),
        height=650
    )

    return fig


# ==========================================
# 4. CSIT 3: DISPLAY RECEIVED POINT CLOUD
# ==========================================

def display_point_cloud(points):

    fig = go.Figure()

    if points is None or len(points) == 0:

        fig.update_layout(
            title="Waiting for CSIT 1 Point Cloud Data",
            height=650
        )

        return fig

    points = np.asarray(points)

    if points.ndim != 2 or points.shape[1] < 3:

        raise ValueError(
            "Point cloud must contain X, Y and Z coordinates"
        )

    fig.add_trace(go.Scatter3d(
        x=points[:, 0],
        y=points[:, 1],
        z=points[:, 2],
        mode="markers",
        marker=dict(
            size=2,
            color=points[:, 2],
            colorscale="Turbo",
            opacity=0.8
        ),
        name="Received Point Cloud"
    ))

    fig.update_layout(
        title="Industrial Plant - Received Point Cloud",
        scene=dict(
            xaxis_title="X Position (m)",
            yaxis_title="Y Position (m)",
            zaxis_title="Height (m)",
            aspectmode="data",
            bgcolor="#142333"
        ),
        paper_bgcolor="#142333",
        font=dict(color="white"),
        height=650
    )

    return fig