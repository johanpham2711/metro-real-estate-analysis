import argparse
import json
import time
from pathlib import Path

import pandas as pd
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError

CACHE_FILE = "geocode_cache.json"
REQUEST_DELAY = 1.0


def load_cache(cache_path: Path) -> dict:
    if cache_path.exists():
        with open(cache_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_cache(cache: dict, cache_path: Path) -> None:
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def geocode_address(address: str, geolocator: Nominatim, cache: dict) -> tuple[float | None, float | None]:
    if address in cache:
        cached = cache[address]
        return cached.get("lat"), cached.get("lng")

    try:
        location = geolocator.geocode(address, timeout=10)
        if location:
            lat, lng = location.latitude, location.longitude
            cache[address] = {"lat": lat, "lng": lng}
            return lat, lng
        else:
            cache[address] = {"lat": None, "lng": None}
            return None, None
    except (GeocoderTimedOut, GeocoderServiceError) as e:
        print(f"Geocoding error for '{address}': {e}")
        return None, None


def geocode_dataframe(df: pd.DataFrame, cache_path: Path) -> pd.DataFrame:
    geolocator = Nominatim(user_agent="metro_real_estate_analysis")
    cache = load_cache(cache_path)

    needs_geocoding = (
        (df["latitude"].isna() | (df["latitude"] == "") | (df["latitude"] == "nan")) &
        df["address"].notna()
    )

    addresses_to_geocode = df.loc[needs_geocoding, "address"].unique()
    total = len(addresses_to_geocode)

    if total == 0:
        print("No addresses need geocoding")
        return df

    print(f"Geocoding {total} unique addresses...")

    for i, address in enumerate(addresses_to_geocode):
        if address in cache:
            continue

        lat, lng = geocode_address(address, geolocator, cache)
        print(f"[{i+1}/{total}] {address[:50]}... -> {lat}, {lng}")
        time.sleep(REQUEST_DELAY)

        if (i + 1) % 10 == 0:
            save_cache(cache, cache_path)

    save_cache(cache, cache_path)

    for idx in df.index[needs_geocoding]:
        address = df.loc[idx, "address"]
        if address in cache and cache[address]["lat"] is not None:
            df.loc[idx, "latitude"] = cache[address]["lat"]
            df.loc[idx, "longitude"] = cache[address]["lng"]

    return df


def main():
    parser = argparse.ArgumentParser(description="Geocode property addresses")
    parser.add_argument("--input", type=str, default="data/processed/listings_clean.csv", help="Input CSV path")
    parser.add_argument("--output", type=str, default="data/processed/listings_clean.csv", help="Output CSV path")
    args = parser.parse_args()

    project_root = Path(__file__).parent.parent
    input_path = project_root / args.input
    output_path = project_root / args.output
    cache_path = project_root / "data" / CACHE_FILE

    print(f"Reading data from {input_path}")
    df = pd.read_csv(input_path)

    df = geocode_dataframe(df, cache_path)

    df.to_csv(output_path, index=False)
    print(f"Saved geocoded data to {output_path}")


if __name__ == "__main__":
    main()
