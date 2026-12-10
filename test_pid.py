import json

from modules.pid_matching import compare_connections

# Read simulated P&ID data
with open("data/pid_connections.json", "r") as file:
    data = json.load(file)

# Compare expected and reconstructed connections
result = compare_connections(
    data["expected_connections"],
    data["reconstructed_connections"]
)

# Display results
print("\n===== P&ID GRAPH VERIFICATION =====")

print("Status:", result["status"])

print("\nMissing Components:")
print(result["missing_components"])

print("\nMissing Connections:")
for connection in result["missing_connections"]:
    print(connection[0], "->", connection[1])

print("\nUnexpected Connections:")
print(result["unexpected_connections"])
