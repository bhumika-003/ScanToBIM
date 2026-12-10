# ==========================================
# CSIT 3 - MOCKUP DETECTION DATA
# ==========================================

detected_objects = [

    {
        "id": "TANK-01",
        "type": "Storage Tank",
        "classification": 98,
        "fit_quality": 95,
        "scanner_coverage": 96,
        "boundary_proximity": 92,
        "status": "Pending"
    },

    {
        "id": "PIPE-01",
        "type": "Horizontal Pipe",
        "classification": 94,
        "fit_quality": 91,
        "scanner_coverage": 88,
        "boundary_proximity": 90,
        "status": "Pending"
    },

    {
        "id": "PIPE-02",
        "type": "Vertical Pipe",
        "classification": 89,
        "fit_quality": 86,
        "scanner_coverage": 65,
        "boundary_proximity": 72,
        "status": "Pending"
    },

    {
        "id": "PUMP-01",
        "type": "Industrial Pump",
        "classification": 97,
        "fit_quality": 93,
        "scanner_coverage": 95,
        "boundary_proximity": 94,
        "status": "Pending"
    },

    {
        "id": "VALVE-01",
        "type": "Control Valve",
        "classification": 82,
        "fit_quality": 78,
        "scanner_coverage": 58,
        "boundary_proximity": 61,
        "status": "Pending"
    }
]


# ==========================================
# STEP 18 - SIMULATED P&ID REFERENCE DATA
# ==========================================

pid_components = [

    {"id": "TANK-01", "type": "Storage Tank"},
    {"id": "PIPE-01", "type": "Horizontal Pipe"},
    {"id": "PIPE-02", "type": "Vertical Pipe"},
    {"id": "PUMP-01", "type": "Industrial Pump"},
    {"id": "VALVE-01", "type": "Control Valve"}

]


# Expected P&ID connections

pid_connections = [

    ("TANK-01", "PIPE-01"),
    ("PIPE-01", "VALVE-01"),
    ("VALVE-01", "PIPE-02"),
    ("PIPE-02", "PUMP-01")

]


# Simulated connections found in 3D plant

detected_connections = [

    ("TANK-01", "PIPE-01"),
    ("PIPE-01", "VALVE-01"),
    ("PIPE-02", "PUMP-01")

]


# ==========================================
# STEP 19 - PREVIOUS PLANT MODEL DATA
# ==========================================

previous_model_objects = [

    {
        "id": "TANK-01",
        "type": "Storage Tank",
        "classification": 98,
        "fit_quality": 95,
        "scanner_coverage": 96,
        "boundary_proximity": 92
    },

    {
        "id": "PIPE-01",
        "type": "Horizontal Pipe",
        "classification": 94,
        "fit_quality": 91,
        "scanner_coverage": 88,
        "boundary_proximity": 90
    },

    {
        "id": "PIPE-02",
        "type": "Vertical Pipe",
        "classification": 89,
        "fit_quality": 86,
        "scanner_coverage": 80,
        "boundary_proximity": 60
    },

    {
        "id": "PUMP-01",
        "type": "Industrial Pump",
        "classification": 97,
        "fit_quality": 93,
        "scanner_coverage": 95,
        "boundary_proximity": 94
    },

    {
        "id": "FILTER-01",
        "type": "Industrial Filter",
        "classification": 90,
        "fit_quality": 88,
        "scanner_coverage": 85,
        "boundary_proximity": 45
    }

]