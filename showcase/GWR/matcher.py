"""
Demo: Generate OSMPIDs for GWR dataset

Workflow:
  1. Convert LV95 (E, N) to WGS84 using pyproj
  2. Reverse-geocode with Nominatim to find best matching OSM object
  3. Match it against the input address and coordinates (with some tolerance)
  4. If match is valid, genereate OSMPID
  5. Write the results back to a new CSV file
"""

import math
import time

import requests
from pyproj import Transformer

import osmpid_core
from osmpid_core.parser import serialize
from osmpid_core.parser import parse
from osmpid_core.osm_client import GeoParquetClient, OsmApiClient

NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"
HEADERS = {"User-Agent": "osmpid-showcase-gwr/1.0"}  # required by Nominatim ToS

transformer = Transformer.from_crs("EPSG:2056", "EPSG:4326", always_xy=True)


def lv95_to_wgs84(easting: float, northing: float) -> tuple[float, float]:
    lon, lat = transformer.transform(easting, northing)
    return lat, lon


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two WGS84 points in metres."""
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def reverse_geocode(lat: float, lon: float) -> dict:
    resp = requests.get(
        NOMINATIM_URL,
        params={
            "lat": lat,
            "lon": lon,
            "format": "jsonv2",
            "zoom": 18,
            "addressdetails": 1,
        },
        headers=HEADERS,
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def search_address(record: tuple) -> dict:
    """Reverse-geocode the LV95 coordinates and return Nominatim's nearest hit."""
    house_no, street, zip_code, city, easting, northing = record
    lat, lon = lv95_to_wgs84(easting, northing)
    result = reverse_geocode(lat, lon)
    return {
        "input": f"{house_no} {street}, {zip_code} {city}",
        "wgs84": (round(lat, 6), round(lon, 6)),
        "osm_type": result.get("osm_type"),
        "osm_id": result.get("osm_id"),
        "display_name": result.get("display_name"),
        "category": result.get("category"),
        "type": result.get("type"),
    }


def match_address(record: tuple, tolerance_m: float = 50.0) -> dict:
    """Reverse-geocode and accept only if address + coords match the input.

    A match requires:
      * house number, street, and postcode equal to the input
      * Nominatim's returned coordinates within `tolerance_m` of the input WGS84
    """
    house_no, street, zip_code, city, easting, northing = record
    lat, lon = lv95_to_wgs84(easting, northing)
    hit = reverse_geocode(lat, lon)
    addr = hit.get("address", {})

    hit_lat = float(hit["lat"]) if hit.get("lat") else None
    hit_lon = float(hit["lon"]) if hit.get("lon") else None
    distance = (
        haversine_m(lat, lon, hit_lat, hit_lon)
        if hit_lat is not None and hit_lon is not None
        else math.inf
    )

    def norm(s: str | None) -> str:
        return (s or "").strip().casefold()

    house_ok = norm(addr.get("house_number")) == norm(str(house_no))
    street_ok = norm(addr.get("road")) == norm(street)  # Nominatim calls it "road"
    zip_ok = norm(addr.get("postcode")) == norm(str(zip_code))
    coord_ok = distance <= tolerance_m

    matched = house_ok and street_ok and zip_ok and coord_ok

    return {
        "input": f"{house_no} {street}, {zip_code} {city}",
        "wgs84": (round(lat, 6), round(lon, 6)),
        "matched": matched,
        "distance_m": round(distance, 1) if math.isfinite(distance) else None,
        "tolerance_m": tolerance_m,
        "checks": {
            "house_number": house_ok,
            "street": street_ok,
            "postcode": zip_ok,
            "within_tolerance": coord_ok,
        },
        "osm_type": hit.get("osm_type"),
        "osm_id": hit.get("osm_id"),
        "display_name": hit.get("display_name"),
        "category": hit.get("category"),
        "type": hit.get("type"),
    }


# ------------------------------------------------------------------------------


def test_demo():
    addresses = [
        (16, "Alte Unterrainstrasse", 9050, "Appenzell", 2749217.371, 1243016.805),
        (1, "Bahnhofstrasse", 8001, "Zürich", 2683141.0, 1247386.0),
    ]

    for addr in addresses:
        result = match_address(addr, tolerance_m=50.0)
        if result["matched"]:
            print(
                f"MATCH    | {result['input']} -> "
                f"{result['osm_type']}/{result['osm_id']} ({result['distance_m']} m)"
            )
        else:
            failed = ",".join(k for k, v in result["checks"].items() if not v) or "n/a"
            print(
                f"NO MATCH | {result['input']} "
                f"(failed: {failed}; distance {result['distance_m']} m)"
            )
        time.sleep(1)  # Nominatim rate limit: max 1 req/sec


def demo():
    from pathlib import Path
    import pandas as pd

    INPUT_FILE = Path(
        "/data/home/erti/PROJECT_repos/GovTech_Hackathon_2026/ogd-osm-bridge/showcase/GWR/data/3101/eingang_entree_entrata.csv"
    ).resolve()
    OSM_OUTPUT_FILE = INPUT_FILE.parent / (
        INPUT_FILE.stem + "_matched" + INPUT_FILE.suffix
    )
    ROW_NAMES = ["DEINR", "STRNAME", "DPLZ4", "DPLZNAME", "DKODE", "DKODN"]

    assert INPUT_FILE.exists(), f"Input file {INPUT_FILE} does not exist."

    df = pd.read_csv(INPUT_FILE, delimiter="\t")

    df["OSMPID"] = None
    df["OSM_TYPE"] = None
    df["OSM_ID"] = None

    STOP = 2**32  # set to None to process all rows

    for index, row in df.iterrows():
        record = tuple(row[ROW_NAMES])
        try:
            match_result = match_address(record, tolerance_m=50.0)
        except Exception as e:
            print(f"Error processing row {index} with record {record}:\n{e}")
            continue
        if match_result["matched"]:
            print(
                f"MATCH    | {index} | {match_result['input']} -> "
                f"{match_result['osm_type']}/{match_result['osm_id']} ({match_result['distance_m']} m)"
            )
            osmpid_result = osmpid_core.generate(
                element_type=osmpid_core.ElementType(match_result["osm_type"]),
                element_id=match_result["osm_id"],
                # tags=[{"building": ""}],
                client=OsmApiClient(),
            )

            if osmpid_result is None:
                print(
                    f"FAILED   | {index} | {match_result}"
                )
                continue

            df.at[index, "OSMPID"] = serialize(osmpid_result)
            df.at[index, "OSM_TYPE"] = match_result["osm_type"]
            df.at[index, "OSM_ID"] = match_result["osm_id"]
        else:
            failed = ",".join(k for k, v in match_result["checks"].items() if not v) or "n/a"
            print(
                f"NO MATCH | {index} | {match_result['input']} "
                f"(failed: {failed}; distance {match_result['distance_m']} m)"
            )
        time.sleep(1)  # Nominatim rate limit: max 1 req/sec
        df.to_csv(OSM_OUTPUT_FILE, index=False, sep="\t")

        if index >= STOP:
            print(f"Reached stop limit of {STOP} rows. Stopping demo.")
            break


# Manuel test/demo
if __name__ == "__main__":
    demo()
