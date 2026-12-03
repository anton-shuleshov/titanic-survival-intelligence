"""Build the offline geography data from the reproducible port/class aggregates."""
from pathlib import Path
import csv
import json

root = Path(__file__).resolve().parents[1]
with (root / "outputs/port_class.csv").open(newline="", encoding="utf-8") as f:
    rows = [{"port":r["embarked"],"pclass":int(r["pclass"]),
             "n":int(r["n"]),"survived":int(r["survived"])}
            for r in csv.DictReader(f)]
assert sum(r["n"] for r in rows) == 1309
assert sum(r["survived"] for r in rows) == 500
assert {r["port"] for r in rows} == {"","C","Q","S"}
assert len({(r["port"],r["pclass"]) for r in rows}) == len(rows)
assert all(0 <= r["survived"] <= r["n"] for r in rows)
features = json.loads((root / "data/reference/natural-earth-europe.json").read_text())
assert len(features) >= 3
(root / "assets").mkdir(exist_ok=True)
(root / "assets/port-map-data.js").write_text(
    "window.TITANIC_MAP = " + json.dumps({"rows":rows,"features":features},
    ensure_ascii=False,separators=(",",":")) + ";\n", encoding="utf-8")
print("Map: all 1309 records and 500 outcomes reconciled; unknown port retained.")
