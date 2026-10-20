"""Export OpenAPI specification to docs/openapi.json (Milestone 5, FR-R1)."""

import json
from pathlib import Path
from kairo_api.main import app

def export_openapi_schema(output_path: Path = Path("docs/openapi.json")):
    """Extract and write OpenAPI schema from FastAPI."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    schema = app.openapi()
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2)
    print(f"OpenAPI schema successfully written to {output_path} ({len(schema.get('paths', {}))} endpoints)")

if __name__ == "__main__":
    export_openapi_schema()
