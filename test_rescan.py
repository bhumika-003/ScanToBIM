from modules.rescan_advisor import recommend_viewpoint

# Simulated coverage from different scanner directions
viewpoints = [
    {"direction": "Front", "coverage": 25},
    {"direction": "Left", "coverage": 45},
    {"direction": "Right", "coverage": 85},
    {"direction": "Back", "coverage": 60},
    {"direction": "Above", "coverage": 50}
]

# Get the best scanning direction
result = recommend_viewpoint(viewpoints)

# Display recommendation
print("\n===== RESCAN RECOMMENDATION =====")

print("Recommended Direction:", result["recommended_view"])
print("Expected Coverage:", result["expected_coverage"], "%")
print("Reason:", result["reason"])