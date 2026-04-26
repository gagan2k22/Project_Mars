import requests

# Get all available routes
print("Checking FastAPI routes...")
response = requests.get("http://localhost:8000/openapi.json")

if response.status_code == 200:
    openapi = response.json()
    paths = openapi.get("paths", {})
    
    print(f"\nTotal paths: {len(paths)}")
    print("\nBudget-related paths:")
    for path in sorted(paths.keys()):
        if "budget" in path.lower():
            methods = list(paths[path].keys())
            print(f"  {path}: {methods}")
else:
    print(f"Failed to get OpenAPI spec: {response.status_code}")
