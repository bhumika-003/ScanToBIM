import json

from modules.trust_engine import evaluate_all

# Read our simulated industrial data
with open("data/sample_objects.json", "r") as file:
    data = json.load(file)

# Extract all industrial objects
objects = data["objects"]

# Run the Trust Signal Engine
results = evaluate_all(objects)

# Display verification results
print("\n===== CSIT 3 TRUST VERIFICATION =====")

for result in results:
    print("\nObject:", result["id"])
    print("Type:", result["type"])
    print("Decision:", result["decision"])

    print("Trust Signals:")

    for name, value in result["signals"].items():
        print(name, ":", round(value * 100, 1), "%")

    print("Reason:", ", ".join(result["reasons"]))