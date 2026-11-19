"""Generate the distributable catalog, allowing only public catalog tables."""
import json
from pathlib import Path
import sqlite3

root = Path(__file__).resolve().parents[1]
with sqlite3.connect(f"file:{root / 'backend/bestiary.db'}?mode=ro", uri=True) as db:
    db.row_factory = sqlite3.Row
    payload = {
        key: [{k: v for k, v in dict(row).items() if k != "id"} for row in db.execute(f"SELECT * FROM {table} ORDER BY name")]
        for key, table in (("creatures", "creature"), ("bosses", "boss"))
    }
(root / "backend/catalog.json").write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")
print({key: len(rows) for key, rows in payload.items()})
