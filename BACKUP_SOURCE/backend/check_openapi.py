import requests
import json

# Get OpenAPI spec
response = requests.get("http://localhost:8000/openapi.json")
openapi = response.json()

# Save to file for inspection
with open("openapi_spec.json", "w") as f:
    json.dump(openapi, f, indent=2)

print("OpenAPI spec saved to openapi_spec.json")

# Check if net-budget path exists
if "/api/budgets/net-budget" in openapi["paths"]:
    print("\n✅ /api/budgets/net-budget EXISTS in OpenAPI spec!")
    print(f"Methods: {list(openapi['paths']['/api/budgets/net-budget'].keys())}")
else:
    print("\n❌ /api/budgets/net-budget NOT in OpenAPI spec")
    print("\nAll budget paths:")
    for path in sorted(openapi["paths"].keys()):
        if "budget" in path.lower():
            print(f"  {path}")
