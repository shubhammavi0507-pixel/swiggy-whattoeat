import json
from pathlib import Path

from app.main import app

target = Path(__file__).resolve().parents[2] / "packages/contracts/openapi.json"
target.write_text(json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n")
