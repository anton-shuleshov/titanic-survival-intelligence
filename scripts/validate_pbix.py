"""Compare the Desktop-saved PBIX report to the freshly generated PBIP.
This checks ZIP integrity and report metadata, not DAX execution or VertiPaq data.
"""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
PBI = ROOT / "powerbi"
source = PBI / "Titanic/Titanic.Report"
saved = PBI / "Titanic.pbix"

def load(data):
    for encoding in ("utf-8-sig", "utf-16"):
        try:
            return json.loads(data.decode(encoding))
        except (UnicodeError, json.JSONDecodeError):
            pass
    raise ValueError("Invalid report JSON")

def projections(v):
    result = set()
    for role, q in v.get("visual", {}).get("query", {}).get("queryState", {}).items():
        for p in q.get("projections", []):
            field = p.get("field", {})
            for kind, details in field.items():
                entity = details.get("Expression", {}).get("SourceRef", {}).get("Entity")
                prop = details.get("Property")
                if entity and prop:
                    result.add((role, kind, entity, prop))
    return result

with ZipFile(saved) as z:
    assert z.testzip() is None, "PBIX ZIP CRC validation failed"
    entries = set(z.namelist())
    assert "DataModel" in entries and z.getinfo("DataModel").file_size > 0
    assert "Report/definition/report.json" in entries
    generated_pages = sorted(p.relative_to(source).as_posix() for p in source.glob("definition/pages/*/page.json"))
    saved_pages = sorted(p.removeprefix("Report/") for p in entries if p.startswith("Report/definition/pages/") and p.endswith("/page.json"))
    assert generated_pages == saved_pages and len(saved_pages) == 10, "Page identity mismatch"
    src_order = load((source / "definition/pages/pages.json").read_bytes())["pageOrder"]
    dst_order = load(z.read("Report/definition/pages/pages.json"))["pageOrder"]
    assert src_order == dst_order, "Page order mismatch"
    for path in generated_pages:
        assert load((source/path).read_bytes())["displayName"] == load(z.read("Report/"+path))["displayName"]
    generated_visuals = sorted(p.relative_to(source).as_posix() for p in source.glob("definition/pages/*/visuals/*/visual.json"))
    saved_visuals = sorted(p.removeprefix("Report/") for p in entries if p.startswith("Report/definition/pages/") and p.endswith("/visual.json"))
    assert generated_visuals == saved_visuals, "Visual identity mismatch"
    maps = 0
    for path in generated_visuals:
        a = load((source/path).read_bytes())
        b = load(z.read("Report/"+path))
        assert a["visual"]["visualType"] == b["visual"]["visualType"], path
        assert projections(a) <= projections(b), f"Missing generated field binding in {path}"
        maps += b["visual"]["visualType"] == "shapeMap"
    assert maps == 2, "Expected two shape maps"
    map_path = "StaticResources/RegisteredResources/embarkation_country_outlines.json"
    a = load((source/map_path).read_bytes())
    b = load(z.read("Report/"+map_path))
    def keys(topology):
        return {g["id"] for obj in topology["objects"].values() for g in obj["geometries"]}
    assert keys(a) == keys(b) and keys(b) == {"S", "C", "Q"}, "Map key mismatch"
    assert a["arcs"] == b["arcs"], "Map coordinate mismatch"
    result = {"pbix": saved.name, "bytes": saved.stat().st_size,
              "sha256": hashlib.sha256(saved.read_bytes()).hexdigest(),
              "pages": len(saved_pages), "visual_containers": len(saved_visuals),
              "shape_maps": maps, "port_proxy_keys": len(keys(b)),
              "archive_crc": "pass", "report_bindings": "pass",
              "scope": "Report structure and ZIP only; embedded model execution and Desktop refresh not tested."}
(PBI/"Titanic/pbix_validation.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
print(json.dumps(result, indent=2))
