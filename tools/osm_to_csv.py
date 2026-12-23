import requests
import pandas as pd
import time
from pathlib import Path


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

CITY = "Bengaluru"

# Approximate Bengaluru bounding box:
# south, west, north, east
BBOX = "12.80,77.40,13.20,77.80"

NUMBER_OF_LOCATIONS = 30

OUTPUT_FILE = Path("data/bengaluru_real_locations.csv")

OVERPASS_URL = "https://overpass-api.de/api/interpreter"


# ---------------------------------------------------------
# OVERPASS QUERY
# ---------------------------------------------------------

QUERY = f"""
[out:json][timeout:60];

(
  nwr["name"]["addr:street"]({BBOX});
  nwr["name"]["addr:housenumber"]["addr:street"]({BBOX});
);

out center tags;
"""


# ---------------------------------------------------------
# FETCH DATA FROM OPENSTREETMAP
# ---------------------------------------------------------

def fetch_osm_locations():

    print("Connecting to OpenStreetMap Overpass API...")
    print("Searching for real mapped locations in Bengaluru...")

    response = requests.post(
        OVERPASS_URL,
        data=QUERY,
        headers={
            "User-Agent": "EcoRoute-MCA-Project/1.0"
        },
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    print(f"Received {len(data['elements'])} OSM objects.")

    return data["elements"]


# ---------------------------------------------------------
# EXTRACT LATITUDE AND LONGITUDE
# ---------------------------------------------------------

def get_coordinates(element):

    # Node
    if "lat" in element and "lon" in element:
        return element["lat"], element["lon"]

    # Way / Relation
    if "center" in element:
        return (
            element["center"]["lat"],
            element["center"]["lon"]
        )

    return None, None


# ---------------------------------------------------------
# CONVERT OSM DATA TO PROJECT CSV FORMAT
# ---------------------------------------------------------

def convert_to_dataframe(elements):

    rows = []
    used_names = set()

    delivery_number = 1

    for element in elements:

        tags = element.get("tags", {})

        name = tags.get("name")

        if not name:
            continue

        latitude, longitude = get_coordinates(element)

        if latitude is None or longitude is None:
            continue

        street = tags.get("addr:street", "").strip()
        house_number = tags.get("addr:housenumber", "").strip()

        if not street:
            continue

        # Avoid duplicate locations with the same name/address
        unique_key = f"{name}|{house_number}|{street}"

        if unique_key in used_names:
            continue

        used_names.add(unique_key)

        address_parts = []

        if house_number:
            address_parts.append(house_number)

        address_parts.append(street)

        address = ", ".join(address_parts)

        city = (
            tags.get("addr:city")
            or tags.get("addr:town")
            or "Bengaluru"
        )

        state = (
            tags.get("addr:state")
            or "Karnataka"
        )

        pincode = (
            tags.get("addr:postcode")
            or ""
        )

        rows.append({
            "delivery_id": f"BLR{delivery_number:03d}",
            "location_name": name,
            "address": address,
            "city": city,
            "state": state,
            "pincode": pincode,
            "latitude": float(latitude),
            "longitude": float(longitude),

            # These are application inputs, not OSM data
            "package_weight": 1.0,
            "priority": "Normal",
            "status": "Pending"
        })

        delivery_number += 1

        if len(rows) >= NUMBER_OF_LOCATIONS:
            break

    return pd.DataFrame(rows)


# ---------------------------------------------------------
# SAVE CSV
# ---------------------------------------------------------

def main():

    elements = fetch_osm_locations()

    df = convert_to_dataframe(elements)

    if df.empty:
        print("\nNo suitable locations were found.")
        print("Try changing the bounding box or OSM query.")
        return

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8"
    )

    print("\n---------------------------------------------")
    print("SUCCESS!")
    print("---------------------------------------------")

    print(f"Real OSM locations extracted: {len(df)}")
    print(f"CSV created at: {OUTPUT_FILE}")

    print("\nFirst few locations:")
    print(
        df[
            [
                "delivery_id",
                "location_name",
                "address",
                "latitude",
                "longitude"
            ]
        ].head(10).to_string(index=False)
    )

    print("\nOpenStreetMap attribution:")
    print("© OpenStreetMap contributors")


if __name__ == "__main__":
    main()