import csv
import hashlib
import json
import re
from pathlib import Path

import pytest
from fastapi import HTTPException
from types import SimpleNamespace
from unittest.mock import AsyncMock

from app.api.locations import _fetch_cities, _fetch_districts, _fetch_mandals, _fetch_states


ROOT = Path(__file__).resolve().parents[2]
GEO = ROOT / "geographic_data"


def _rows(name):
    with (GEO / "derived" / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _norm(value):
    return re.sub(r"[^a-z0-9]", "", value.lower())


def test_source_coverage_and_india_official_counts():
    summary = json.loads((GEO / "derived" / "coverage_summary.json").read_text(encoding="utf-8"))
    assert set(summary["counts_by_country"]) == {"AU", "CA", "DE", "IN", "SG", "AE", "GB", "US"}
    states = _rows("states.csv")
    india_states = {row["name"] for row in states if row["country_iso2"] == "IN"}
    assert len(india_states) == 36
    assert "Andaman and Nicobar Islands" in india_states
    assert sum(row["country_iso2"] == "IN" and row["state_name"] == "Andhra Pradesh" for row in _rows("districts.csv")) == 28
    tg = [row["name"] for row in _rows("districts.csv") if row["country_iso2"] == "IN" and row["state_name"] == "Telangana"]
    assert len(tg) == 33
    assert {"Markapuram", "Polavaram"}.issubset({row["name"] for row in _rows("districts.csv") if row["state_name"] == "Andhra Pradesh"})
    assert summary["total_records"] == {
        "states_provinces": 140,
        "districts": 6757,
        "cities_towns": 43047,
        "mandals_tehsils": 5633,
    }


def test_source_hierarchy_has_no_normalized_duplicates_or_orphans():
    states = _rows("states.csv")
    districts = _rows("districts.csv")
    cities = _rows("cities.csv")
    mandals = _rows("mandals.csv")
    state_keys = {(row["country_iso2"], _norm(row["name"])) for row in states}
    district_keys = {(row["country_iso2"], _norm(row["state_name"]), _norm(row["name"])) for row in districts}
    assert len(state_keys) == len(states)
    assert len(district_keys) == len(districts)
    assert all((row["country_iso2"], _norm(row["state_name"])) in state_keys for row in districts)
    assert all((row["country_iso2"], _norm(row["state_name"]), _norm(row["district_name"])) in district_keys for row in cities + mandals)
    assert len({(row["country_iso2"], _norm(row["state_name"]), _norm(row["district_name"]), _norm(row["name"])) for row in cities}) == len(cities)
    assert len({(row["country_iso2"], _norm(row["state_name"]), _norm(row["district_name"]), _norm(row["name"])) for row in mandals}) == len(mandals)


def test_downloaded_geonames_files_match_hash_manifest():
    manifest = json.loads((GEO / "source" / "download_manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["files"]) == 12
    for item in manifest["files"]:
        source = GEO / "source" / item["file"]
        assert source.stat().st_size == item["bytes"]
        assert hashlib.sha256(source.read_bytes()).hexdigest() == item["sha256"]
    official = GEO / "source" / "india_current_district_registers.json"
    assert hashlib.sha256(official.read_bytes()).hexdigest() == "f882970c5f7dd9a7aa58c6213af05c1fd558bcd53e057a5e737ba67f70204812"


def test_derived_files_match_hash_manifest():
    manifest = json.loads((GEO / "derived_manifest.json").read_text(encoding="utf-8"))
    for item in manifest["files"]:
        source = GEO / item["file"]
        assert source.stat().st_size == item["bytes"]
        assert hashlib.sha256(source.read_bytes()).hexdigest() == item["sha256"]


def test_derived_files_match_hash_manifest():
    manifest = json.loads((GEO / "derived_manifest.json").read_text(encoding="utf-8"))
    for item in manifest["files"]:
        source = GEO / item["file"]
        assert source.stat().st_size == item["bytes"]
        assert hashlib.sha256(source.read_bytes()).hexdigest() == item["sha256"]


def test_generated_sql_is_transactional_and_non_destructive():
    sql = (GEO / "import_locations.sql").read_text(encoding="utf-8")
    assert sql.lstrip().startswith("-- Idempotent")
    assert "BEGIN;" in sql and sql.rstrip().endswith("COMMIT;")
    assert "INSERT INTO states_provinces" in sql
    assert sql.index("INSERT INTO states_provinces") < sql.index("INSERT INTO districts") < sql.index("INSERT INTO mandals_tehsils") < sql.index("INSERT INTO cities_towns")
    assert not re.search(r"\b(DELETE\s+FROM|DROP\s+TABLE|ALTER\s+TABLE|TRUNCATE)\b", sql, re.I)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "endpoint,kwargs",
    [
        (_fetch_states, {"country_id": 999999}),
        (_fetch_districts, {"state_id": 999999}),
        (_fetch_cities, {"district_id": 999999}),
        (_fetch_mandals, {"district_id": 999999}),
    ],
)
async def test_location_apis_return_404_for_unknown_parent(endpoint, kwargs):
    db = AsyncMock()
    result = SimpleNamespace(scalar_one_or_none=lambda: None)
    db.execute.return_value = result
    with pytest.raises(HTTPException) as error:
        await endpoint(db, **kwargs)
    assert error.value.status_code == 404
