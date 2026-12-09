"""Build normalized, source-traceable location files from downloaded GeoNames dumps.

Run from repository root after placing the daily GeoNames source files under
geographic_data/source/. No database connection is used by this script.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"
OUTPUT = ROOT / "derived"
COUNTRIES = {"AU", "CA", "DE", "IN", "SG", "AE", "GB", "US"}
INDIA_REGISTERS = json.loads((SOURCE / "india_current_district_registers.json").read_text(encoding="utf-8"))
AP = [(item["code"], item["name"]) for item in INDIA_REGISTERS["sources"]["andhra_pradesh"]["items"]]
TELANGANA = INDIA_REGISTERS["sources"]["telangana"]["items"]


def ascii_name(value: str) -> str:
    return unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()


def norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", ascii_name(value))


def read_code_file(name: str, key_cols: int) -> dict[str, tuple[str, str, str]]:
    result = {}
    with (SOURCE / name).open(encoding="utf-8") as stream:
        for raw in stream:
            fields = raw.rstrip("\n").split("\t")
            if len(fields) >= key_cols + 3:
                result[fields[0]] = (fields[1], fields[2], fields[3])
    return result


def write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def file_metadata(path: Path) -> dict:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return {"file": str(path.relative_to(ROOT)).replace("\\", "/"), "bytes": path.stat().st_size, "sha256": digest.hexdigest()}


def sql_text(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def values_inserts(table: str, columns: list[str], rows: list[dict], keys: list[str]) -> str:
    statements = []
    for start in range(0, len(rows), 500):
        batch = rows[start:start + 500]
        values = []
        for row in batch:
            values.append("(" + ", ".join(sql_text(str(row.get(key, "") or "")) for key in keys) + ")")
        statements.append(f"INSERT INTO {table} ({', '.join(columns)}) VALUES\n" + ",\n".join(values) + ";")
    return "\n\n".join(statements)


def stage_sql(states: list[dict], districts: list[dict], mandals: list[dict], cities: list[dict]) -> str:
    pieces = [
        "CREATE TEMP TABLE _loc_stage_states (country_iso2 text, source_code text, name text) ON COMMIT DROP;",
        values_inserts("_loc_stage_states", ["country_iso2", "source_code", "name"], states, ["country_iso2", "source_code", "name"]),
        "CREATE TEMP TABLE _loc_stage_districts (country_iso2 text, state_name text, name text) ON COMMIT DROP;",
        values_inserts("_loc_stage_districts", ["country_iso2", "state_name", "name"], districts, ["country_iso2", "state_name", "name"]),
        "CREATE TEMP TABLE _loc_stage_mandals (country_iso2 text, state_name text, district_name text, name text) ON COMMIT DROP;",
        values_inserts("_loc_stage_mandals", ["country_iso2", "state_name", "district_name", "name"], mandals, ["country_iso2", "state_name", "district_name", "name"]),
        "CREATE TEMP TABLE _loc_stage_cities (country_iso2 text, state_name text, district_name text, name text) ON COMMIT DROP;",
        values_inserts("_loc_stage_cities", ["country_iso2", "state_name", "district_name", "name"], cities, ["country_iso2", "state_name", "district_name", "name"]),
    ]
    return "\n\n".join(x for x in pieces if x)


def generate_sql(states: list[dict], districts: list[dict], mandals: list[dict], cities: list[dict]) -> None:
    stage = stage_sql(states, districts, mandals, cities)
    norm_s = "lower(regexp_replace(trim({}), '[^[:alnum:]]', '', 'g'))"
    preview = f"""-- Read-only preview. Run this separately in Supabase SQL Editor.
BEGIN;
{stage}
SELECT 'states_provinces' AS table_name, count(*) AS would_insert
FROM _loc_stage_states x JOIN countries c ON c.iso2=x.country_iso2 AND c.is_active
WHERE NOT EXISTS (SELECT 1 FROM states_provinces s WHERE s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.name')})
UNION ALL
SELECT 'districts', count(*) FROM _loc_stage_districts x
JOIN countries c ON c.iso2=x.country_iso2 AND c.is_active
JOIN _loc_stage_states ss ON ss.country_iso2=x.country_iso2 AND {norm_s.format('ss.name')}={norm_s.format('x.state_name')}
WHERE NOT EXISTS (SELECT 1 FROM states_provinces s JOIN districts d ON d.state_id=s.id
 WHERE s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.state_name')} AND {norm_s.format('d.name')}={norm_s.format('x.name')})
UNION ALL
SELECT 'mandals_tehsils', count(*) FROM _loc_stage_mandals x
JOIN countries c ON c.iso2=x.country_iso2 AND c.is_active
WHERE NOT EXISTS (SELECT 1 FROM states_provinces s JOIN districts d ON d.state_id=s.id JOIN mandals_tehsils m ON m.district_id=d.id
 WHERE s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.state_name')} AND {norm_s.format('d.name')}={norm_s.format('x.district_name')} AND {norm_s.format('m.name')}={norm_s.format('x.name')})
UNION ALL
SELECT 'cities_towns', count(*) FROM _loc_stage_cities x
JOIN countries c ON c.iso2=x.country_iso2 AND c.is_active
WHERE NOT EXISTS (SELECT 1 FROM states_provinces s JOIN districts d ON d.state_id=s.id JOIN cities_towns t ON t.state_id=s.id AND t.district_id=d.id
 WHERE s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.state_name')} AND {norm_s.format('d.name')}={norm_s.format('x.district_name')} AND {norm_s.format('t.name')}={norm_s.format('x.name')});

SELECT 'unmatched_existing_AP_districts' AS conflict, count(*) AS rows
FROM districts d JOIN states_provinces s ON s.id=d.state_id JOIN countries c ON c.id=s.country_id
WHERE c.iso2='IN' AND {norm_s.format('s.name')}='andhrapradesh'
AND NOT EXISTS (SELECT 1 FROM _loc_stage_districts x WHERE x.country_iso2='IN' AND {norm_s.format('x.state_name')}={norm_s.format('s.name')} AND {norm_s.format('x.name')}={norm_s.format('d.name')});

SELECT 'inactive_source_matches' AS conflict, count(*) AS rows FROM (
 SELECT s.id FROM _loc_stage_states x JOIN countries c ON c.iso2=x.country_iso2
 JOIN states_provinces s ON s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.name')} WHERE NOT s.is_active
 UNION ALL
 SELECT d.id FROM _loc_stage_districts x JOIN countries c ON c.iso2=x.country_iso2
 JOIN states_provinces s ON s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.state_name')}
 JOIN districts d ON d.state_id=s.id AND {norm_s.format('d.name')}={norm_s.format('x.name')} WHERE NOT d.is_active
 UNION ALL
 SELECT m.id FROM _loc_stage_mandals x JOIN countries c ON c.iso2=x.country_iso2
 JOIN states_provinces s ON s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.state_name')}
 JOIN districts d ON d.state_id=s.id AND {norm_s.format('d.name')}={norm_s.format('x.district_name')}
 JOIN mandals_tehsils m ON m.district_id=d.id AND {norm_s.format('m.name')}={norm_s.format('x.name')} WHERE NOT m.is_active
 UNION ALL
 SELECT t.id FROM _loc_stage_cities x JOIN countries c ON c.iso2=x.country_iso2
 JOIN states_provinces s ON s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.state_name')}
 JOIN districts d ON d.state_id=s.id AND {norm_s.format('d.name')}={norm_s.format('x.district_name')}
 JOIN cities_towns t ON t.state_id=s.id AND t.district_id=d.id AND {norm_s.format('t.name')}={norm_s.format('x.name')} WHERE NOT t.is_active
) inactive_matches;
ROLLBACK;
"""
    (ROOT / "preview_import.sql").write_text(preview, encoding="utf-8")

    importer = f"""-- Idempotent geographic import for the existing schema. No schema DDL or deletes.
-- Run preview_import.sql first. This transaction aborts if existing AP districts need reconciliation.
BEGIN;
SET LOCAL lock_timeout = '10s';
LOCK TABLE countries, states_provinces, districts, cities_towns, mandals_tehsils IN SHARE ROW EXCLUSIVE MODE;
{stage}
DO $$ BEGIN
  IF (SELECT count(*) FROM countries WHERE is_active AND iso2 IN ('AU','CA','DE','IN','SG','AE','GB','US')) <> 8 THEN
    RAISE EXCEPTION 'Expected all eight existing supported active countries; no rows imported';
  END IF;
  IF EXISTS (
    SELECT 1 FROM districts d JOIN states_provinces s ON s.id=d.state_id JOIN countries c ON c.id=s.country_id
    WHERE c.iso2='IN' AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g'))='andhrapradesh'
      AND NOT EXISTS (SELECT 1 FROM _loc_stage_districts x
        WHERE x.country_iso2='IN' AND lower(regexp_replace(trim(x.state_name), '[^[:alnum:]]', '', 'g'))=lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g'))
          AND lower(regexp_replace(trim(x.name), '[^[:alnum:]]', '', 'g'))=lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g')))
  ) THEN RAISE EXCEPTION 'Existing Andhra Pradesh district names do not match the current 28-name register. Review preview and reconcile district/child relationships before importing.';
  END IF;
  IF EXISTS (
    SELECT 1 FROM _loc_stage_states x JOIN countries c ON c.iso2=x.country_iso2
    JOIN states_provinces s ON s.country_id=c.id AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g'))=lower(regexp_replace(trim(x.name), '[^[:alnum:]]', '', 'g')) WHERE NOT s.is_active
    UNION ALL
    SELECT 1 FROM _loc_stage_districts x JOIN countries c ON c.iso2=x.country_iso2
    JOIN states_provinces s ON s.country_id=c.id AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g'))=lower(regexp_replace(trim(x.state_name), '[^[:alnum:]]', '', 'g'))
    JOIN districts d ON d.state_id=s.id AND lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g'))=lower(regexp_replace(trim(x.name), '[^[:alnum:]]', '', 'g')) WHERE NOT d.is_active
    UNION ALL
    SELECT 1 FROM _loc_stage_mandals x JOIN countries c ON c.iso2=x.country_iso2
    JOIN states_provinces s ON s.country_id=c.id AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g'))=lower(regexp_replace(trim(x.state_name), '[^[:alnum:]]', '', 'g'))
    JOIN districts d ON d.state_id=s.id AND lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g'))=lower(regexp_replace(trim(x.district_name), '[^[:alnum:]]', '', 'g'))
    JOIN mandals_tehsils m ON m.district_id=d.id AND lower(regexp_replace(trim(m.name), '[^[:alnum:]]', '', 'g'))=lower(regexp_replace(trim(x.name), '[^[:alnum:]]', '', 'g')) WHERE NOT m.is_active
    UNION ALL
    SELECT 1 FROM _loc_stage_cities x JOIN countries c ON c.iso2=x.country_iso2
    JOIN states_provinces s ON s.country_id=c.id AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g'))=lower(regexp_replace(trim(x.state_name), '[^[:alnum:]]', '', 'g'))
    JOIN districts d ON d.state_id=s.id AND lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g'))=lower(regexp_replace(trim(x.district_name), '[^[:alnum:]]', '', 'g'))
    JOIN cities_towns t ON t.state_id=s.id AND t.district_id=d.id AND lower(regexp_replace(trim(t.name), '[^[:alnum:]]', '', 'g'))=lower(regexp_replace(trim(x.name), '[^[:alnum:]]', '', 'g')) WHERE NOT t.is_active
  ) THEN RAISE EXCEPTION 'An inactive record matches current source data. Review the preview and decide whether it is obsolete before importing.';
  END IF;
END $$;

INSERT INTO states_provinces (country_id, name, code, is_active)
SELECT c.id, x.name, NULLIF(x.source_code,''), TRUE FROM _loc_stage_states x
JOIN countries c ON c.iso2=x.country_iso2 AND c.is_active
WHERE NOT EXISTS (SELECT 1 FROM states_provinces s WHERE s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.name')});

INSERT INTO districts (state_id, name, is_active)
SELECT s.id, x.name, TRUE FROM _loc_stage_districts x
JOIN countries c ON c.iso2=x.country_iso2 AND c.is_active
JOIN states_provinces s ON s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.state_name')}
WHERE NOT EXISTS (SELECT 1 FROM districts d WHERE d.state_id=s.id AND {norm_s.format('d.name')}={norm_s.format('x.name')});

INSERT INTO mandals_tehsils (district_id, name, is_active)
SELECT d.id, x.name, TRUE FROM _loc_stage_mandals x
JOIN countries c ON c.iso2=x.country_iso2 AND c.is_active
JOIN states_provinces s ON s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.state_name')}
JOIN districts d ON d.state_id=s.id AND {norm_s.format('d.name')}={norm_s.format('x.district_name')}
WHERE NOT EXISTS (SELECT 1 FROM mandals_tehsils m WHERE m.district_id=d.id AND {norm_s.format('m.name')}={norm_s.format('x.name')});

INSERT INTO cities_towns (state_id, district_id, name, is_active)
SELECT s.id, d.id, x.name, TRUE FROM _loc_stage_cities x
JOIN countries c ON c.iso2=x.country_iso2 AND c.is_active
JOIN states_provinces s ON s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.state_name')}
JOIN districts d ON d.state_id=s.id AND {norm_s.format('d.name')}={norm_s.format('x.district_name')}
WHERE NOT EXISTS (SELECT 1 FROM cities_towns t WHERE t.state_id=s.id AND t.district_id=d.id AND {norm_s.format('t.name')}={norm_s.format('x.name')});

-- Results are counts present after this import; existing primary keys are retained.
SELECT 'states_provinces' AS table_name, count(*) AS source_rows_present FROM _loc_stage_states x
JOIN countries c ON c.iso2=x.country_iso2 JOIN states_provinces s ON s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.name')}
UNION ALL SELECT 'districts', count(*) FROM _loc_stage_districts x JOIN countries c ON c.iso2=x.country_iso2
JOIN states_provinces s ON s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.state_name')}
JOIN districts d ON d.state_id=s.id AND {norm_s.format('d.name')}={norm_s.format('x.name')}
UNION ALL SELECT 'mandals_tehsils', count(*) FROM _loc_stage_mandals x JOIN countries c ON c.iso2=x.country_iso2
JOIN states_provinces s ON s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.state_name')}
JOIN districts d ON d.state_id=s.id AND {norm_s.format('d.name')}={norm_s.format('x.district_name')}
JOIN mandals_tehsils m ON m.district_id=d.id AND {norm_s.format('m.name')}={norm_s.format('x.name')}
UNION ALL SELECT 'cities_towns', count(*) FROM _loc_stage_cities x JOIN countries c ON c.iso2=x.country_iso2
JOIN states_provinces s ON s.country_id=c.id AND {norm_s.format('s.name')}={norm_s.format('x.state_name')}
JOIN districts d ON d.state_id=s.id AND {norm_s.format('d.name')}={norm_s.format('x.district_name')}
JOIN cities_towns t ON t.state_id=s.id AND t.district_id=d.id AND {norm_s.format('t.name')}={norm_s.format('x.name')};
COMMIT;
"""
    (ROOT / "import_locations.sql").write_text(importer, encoding="utf-8")


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    admin1 = read_code_file("admin1CodesASCII.txt", 1)
    admin2 = read_code_file("admin2Codes.txt", 1)
    state_rows: dict[tuple[str, str], dict] = {}
    district_rows: dict[tuple[str, str], dict] = {}
    city_by_key: dict[tuple[str, str, str], dict] = {}
    mandal_by_key: dict[tuple[str, str, str], dict] = {}
    rejects = Counter()

    for code, (name, ascii_value, geoname_id) in admin1.items():
        name = ascii_value or name
        iso2, _, state_code = code.partition(".")
        if iso2 not in COUNTRIES or iso2 == "SG":
            continue
        if iso2 == "IN" and state_code == "01":
            name = "Andaman and Nicobar Islands"
        if len(name) > 100:
            rejects["state_name_over_100"] += 1
            continue
        state_rows[(iso2, state_code)] = {
            "country_iso2": iso2, "source_code": state_code, "name": name,
            "source_geoname_id": geoname_id,
        }

    for code, (name, ascii_value, geoname_id) in admin2.items():
        name = ascii_value or name
        parts = code.split(".")
        if len(parts) != 3 or parts[0] not in COUNTRIES or parts[0] == "SG":
            continue
        iso2, state_code, district_code = parts
        if (iso2, state_code) not in state_rows:
            rejects["district_missing_state"] += 1
            continue
        if len(name) > 100:
            rejects["district_name_over_100"] += 1
            continue
        if iso2 == "IN" and state_code in {"02", "40"}:
            continue
        district_rows[(iso2, code)] = {
            "country_iso2": iso2, "state_source_code": state_code,
            "source_code": district_code, "state_name": state_rows[(iso2, state_code)]["name"],
            "name": name, "source_geoname_id": geoname_id,
        }

    # Germany's administrative county level is represented by GeoNames ADM3
    # (Kreise/kreisfreie Städte); ADM2 contains only its 19 Regierungsbezirke.
    with ZipFile(SOURCE / "DE.zip") as archive:
        with archive.open("DE.txt") as stream:
            for raw in stream:
                f = raw.decode("utf-8").rstrip("\n").split("\t")
                if len(f) < 19 or f[6] != "A" or f[7] != "ADM3":
                    continue
                state_code, adm2_code, district_code = f[10], f[11], f[12]
                if ("DE", state_code) not in state_rows or not district_code or len(f[2] or f[1]) > 100:
                    continue
                key = f"DE.{state_code}.{adm2_code}.{district_code}"
                district_rows[("DE", key)] = {
                    "country_iso2": "DE", "state_source_code": state_code,
                    "source_code": f"{adm2_code}.{district_code}",
                    "state_name": state_rows[("DE", state_code)]["name"],
                    "name": f[2] or f[1], "source_geoname_id": f[0],
                }
    for key in [k for k in district_rows if k[0] == "DE" and k[1].count(".") == 2]:
        del district_rows[key]

    # Replace stale GeoNames district coverage with current government registers.
    ap_state = next((v for (cc, _), v in state_rows.items() if cc == "IN" and norm(v["name"]) == "andhrapradesh"), None)
    tg_state = next((v for (cc, _), v in state_rows.items() if cc == "IN" and norm(v["name"]) == "telangana"), None)
    if not ap_state or not tg_state or len(AP) != 28 or len(TELANGANA) != 33:
        raise RuntimeError("Expected official India states and current AP/Telangana lists were not found")
    if sum(cc == "IN" for cc, _ in state_rows) != 36:
        raise RuntimeError("India must have 28 states and 8 union territories in the source code file")
    for code in list(district_rows):
        row = district_rows[code]
        if row["country_iso2"] == "IN" and row["state_source_code"] in {"02", "40"}:
            del district_rows[code]
    for source_code, name in AP:
        district_rows[("IN", f"official-ap.{source_code}")] = {
            "country_iso2": "IN", "state_source_code": "02", "source_code": source_code,
            "state_name": ap_state["name"], "name": name, "source_geoname_id": "",
        }
    for name in TELANGANA:
        # Keep the official register spelling; never attach by a guessed district code.
        district_rows[("IN", f"official-tg.{norm(name)}")] = {
            "country_iso2": "IN", "state_source_code": "40", "source_code": "",
            "state_name": tg_state["name"], "name": name, "source_geoname_id": "",
        }

    # India ADM3 features are the available GeoNames subdistrict-like units.
    # AP/Telangana are excluded: current boundaries require the LGD/state source.
    for iso2 in sorted(COUNTRIES - {"SG"}):
        with ZipFile(SOURCE / f"{iso2}.zip") as archive:
            with archive.open(f"{iso2}.txt") as stream:
                for raw in stream:
                    fields = raw.decode("utf-8").rstrip("\n").split("\t")
                    if len(fields) < 19:
                        rejects["bad_geonames_row"] += 1
                        continue
                    geoname_id, name = fields[0], fields[2] or fields[1]
                    feature_class, feature_code, row_cc = fields[6], fields[7], fields[8]
                    state_code, district_code, subdistrict_code = fields[10], fields[11], fields[12]
                    if row_cc != iso2:
                        continue
                    if feature_class == "A" and feature_code == "ADM3" and iso2 == "IN":
                        if state_code in {"02", "40"} or len(name) > 100:
                            continue
                        district_key = f"IN.{state_code}.{district_code}"
                        if ("IN", district_key) not in district_rows or not subdistrict_code:
                            rejects["mandal_parent_not_resolved"] += 1
                            continue
                        key = ("IN", district_key, norm(name))
                        mandal_by_key.setdefault(key, {
                            "country_iso2": "IN", "state_source_code": state_code,
                            "district_source_code": district_code,
                            "state_name": state_rows[("IN", state_code)]["name"],
                            "district_name": district_rows[("IN", district_key)]["name"],
                            "name": name, "source_geoname_id": geoname_id,
                        })

    # Places come from the publisher's documented cities1000 extract (not a guessed
    # population filter). Require both parent codes to resolve before inclusion.
    with ZipFile(SOURCE / "cities1000.zip") as archive:
        place_file = "cities1000.txt"
        with archive.open(place_file) as stream:
            for raw in stream:
                fields = raw.decode("utf-8").rstrip("\n").split("\t")
                if len(fields) < 19 or fields[8] not in COUNTRIES or fields[8] == "SG":
                    continue
                iso2, state_code, district_code = fields[8], fields[10], fields[11]
                if not state_code or not district_code or len(fields[2] or fields[1]) > 100:
                    rejects["place_without_parent_or_name_length"] += 1
                    continue
                district_key = (
                    f"DE.{state_code}.{fields[11]}.{fields[12]}" if iso2 == "DE"
                    else f"{iso2}.{state_code}.{district_code}"
                )
                if iso2 == "IN" and state_code in {"02", "40"}:
                    continue
                if (iso2, state_code) not in state_rows or (iso2, district_key) not in district_rows:
                    rejects["place_parent_not_resolved"] += 1
                    continue
                place_name = fields[2] or fields[1]
                key = (iso2, district_key, norm(place_name))
                row = {
                    "country_iso2": iso2, "state_source_code": state_code,
                    "district_source_code": district_code,
                    "state_name": state_rows[(iso2, state_code)]["name"],
                    "district_name": district_rows[(iso2, district_key)]["name"],
                    "name": place_name, "population": fields[14],
                    "feature_code": fields[7], "source_geoname_id": fields[0],
                }
                old = city_by_key.get(key)
                if not old or int(row["population"] or 0) > int(old["population"] or 0):
                    city_by_key[key] = row

    sg_data = json.loads((ROOT / "singapore_planning_areas.json").read_text(encoding="utf-8"))
    sg_states = []
    sg_districts = []
    for region, areas in sg_data["areas_by_region"].items():
        sg_states.append({"country_iso2": "SG", "source_code": "", "name": region, "source_geoname_id": ""})
        for area in areas:
            sg_districts.append({"country_iso2": "SG", "state_source_code": region, "source_code": "", "state_name": region, "name": area, "source_geoname_id": ""})
    if len(sg_states) != 5 or len(sg_districts) != 55:
        raise RuntimeError("Singapore planning region/area counts did not validate")
    for row in sg_states:
        state_rows[("SG", row["name"])] = row
    for row in sg_districts:
        district_rows[("SG", f"SG.{norm(row['state_name'])}.{norm(row['name'])}")] = row

    states = sorted(state_rows.values(), key=lambda r: (r["country_iso2"], r["name"].casefold()))
    districts = sorted(district_rows.values(), key=lambda r: (r["country_iso2"], r["state_name"].casefold(), r["name"].casefold()))
    mandals = sorted(mandal_by_key.values(), key=lambda r: (r["state_name"].casefold(), r["district_name"].casefold(), r["name"].casefold()))
    cities = sorted(city_by_key.values(), key=lambda r: (r["country_iso2"], r["state_name"].casefold(), r["district_name"].casefold(), r["name"].casefold()))

    # Guard the exported source data before emitting the SQL.
    state_keys = [(r["country_iso2"], norm(r["name"])) for r in states]
    district_keys = [(r["country_iso2"], norm(r["state_name"]), norm(r["name"])) for r in districts]
    if len(state_keys) != len(set(state_keys)):
        raise RuntimeError("Duplicate normalized state/province names under a country")
    if len(district_keys) != len(set(district_keys)):
        raise RuntimeError("Duplicate normalized district names under a state")
    state_names = {(r["country_iso2"], norm(r["name"])) for r in states}
    district_names = {(r["country_iso2"], norm(r["state_name"]), norm(r["name"])) for r in districts}
    if any((r["country_iso2"], norm(r["state_name"])) not in state_names for r in districts):
        raise RuntimeError("Orphan district state parent")
    if any((r["country_iso2"], norm(r["state_name"]), norm(r["district_name"])) not in district_names for r in cities + mandals):
        raise RuntimeError("Orphan city/subdivision district parent")
    if len(cities) != len({(r["country_iso2"], norm(r["state_name"]), norm(r["district_name"]), norm(r["name"])) for r in cities}):
        raise RuntimeError("Duplicate normalized city/town under district")
    if len(mandals) != len({(r["country_iso2"], norm(r["state_name"]), norm(r["district_name"]), norm(r["name"])) for r in mandals}):
        raise RuntimeError("Duplicate normalized subdivision under district")

    write_csv(OUTPUT / "states.csv", ["country_iso2", "source_code", "name", "source_geoname_id"], states)
    write_csv(OUTPUT / "districts.csv", ["country_iso2", "state_source_code", "source_code", "state_name", "name", "source_geoname_id"], districts)
    write_csv(OUTPUT / "mandals.csv", ["country_iso2", "state_source_code", "district_source_code", "state_name", "district_name", "name", "source_geoname_id"], mandals)
    write_csv(OUTPUT / "cities.csv", ["country_iso2", "state_source_code", "district_source_code", "state_name", "district_name", "name", "population", "feature_code", "source_geoname_id"], cities)
    summary = {
        "retrieved": "2026-12-09",
        "countries": sorted(COUNTRIES),
        "counts_by_country": {},
        "total_records": {"states_provinces": len(states), "districts": len(districts), "cities_towns": len(cities), "mandals_tehsils": len(mandals)},
        "integrity_checks": {
            "normalized_duplicate_states": 0,
            "normalized_duplicate_districts_under_state": 0,
            "normalized_duplicate_cities_under_district": 0,
            "normalized_duplicate_subdivisions_under_district": 0,
            "orphan_district_state_parents": 0,
            "orphan_city_or_subdivision_district_parents": 0,
            "database_integrity_checked": False,
        },
        "excluded": dict(rejects),
        "notes": [
            "Singapore has 5 official planning regions and 55 planning areas; no city records were inferred from GeoNames because the dump lacks usable parent codes.",
            "Cities are GeoNames cities1000 records with resolved ADM1/ADM2 parents; this is a documented populated-place subset, not every settlement.",
            "India ADM3-derived subdivisions exclude Andhra Pradesh and Telangana because GeoNames' current local boundaries were not verified against the required current LGD/state sources.",
            "India AP district records come from the AEPOS government register (28); Telangana district names come from its state portal (33).",
            "No postal code records are included.",
        ],
    }
    for iso2 in sorted(COUNTRIES):
        summary["counts_by_country"][iso2] = {
            "states_provinces": sum(r["country_iso2"] == iso2 for r in states),
            "districts": sum(r["country_iso2"] == iso2 for r in districts),
            "cities_towns": sum(r["country_iso2"] == iso2 for r in cities),
            "mandals_tehsils": sum(r["country_iso2"] == iso2 for r in mandals),
        }
    (OUTPUT / "coverage_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    generate_sql(states, districts, mandals, cities)
    generated_files = [
        OUTPUT / "states.csv", OUTPUT / "districts.csv", OUTPUT / "cities.csv", OUTPUT / "mandals.csv",
        OUTPUT / "coverage_summary.json", ROOT / "import_locations.sql", ROOT / "preview_import.sql",
    ]
    (ROOT / "derived_manifest.json").write_text(
        json.dumps({"generated_date": "2026-12-09", "files": [file_metadata(path) for path in generated_files]}, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(summary["total_records"], indent=2))
    for country, counts in summary["counts_by_country"].items():
        print(country, json.dumps(counts))


if __name__ == "__main__":
    main()
