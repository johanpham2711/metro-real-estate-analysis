import argparse
from math import radians, sin, cos, sqrt, atan2
from pathlib import Path

import pandas as pd
import geopandas as gpd
from shapely.geometry import Point

EARTH_RADIUS_M = 6_371_000
MAX_DISTANCE_M = 500


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1_rad, lon1_rad = radians(lat1), radians(lon1)
    lat2_rad, lon2_rad = radians(lat2), radians(lon2)

    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad

    a = sin(dlat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return EARTH_RADIUS_M * c


def load_stations(stations_path: Path) -> pd.DataFrame:
    return pd.read_csv(stations_path)


def load_listings(listings_path: Path) -> pd.DataFrame:
    df = pd.read_csv(listings_path)
    df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce")
    df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce")
    return df


def compute_distances(listings_df: pd.DataFrame, stations_df: pd.DataFrame) -> pd.DataFrame:
    valid_coords = listings_df["latitude"].notna() & listings_df["longitude"].notna()
    df = listings_df[valid_coords].copy()

    dropped = len(listings_df) - len(df)
    if dropped > 0:
        print(f"Dropped {dropped} listings with missing coordinates")

    nearest_stations = []
    distances = []

    for _, listing in df.iterrows():
        min_distance = float("inf")
        nearest = None

        for _, station in stations_df.iterrows():
            dist = haversine_distance(
                listing["latitude"], listing["longitude"],
                station["latitude"], station["longitude"]
            )
            if dist < min_distance:
                min_distance = dist
                nearest = station["station_name"]

        nearest_stations.append(nearest)
        distances.append(min_distance)

    df["nearest_station"] = nearest_stations
    df["distance_to_nearest_m"] = distances

    return df


def filter_by_radius(df: pd.DataFrame, max_distance: float = MAX_DISTANCE_M) -> pd.DataFrame:
    filtered = df[df["distance_to_nearest_m"] <= max_distance].copy()
    print(f"Filtered to {len(filtered)} listings within {max_distance}m of stations")
    return filtered


def create_geodataframe(df: pd.DataFrame) -> gpd.GeoDataFrame:
    geometry = [Point(xy) for xy in zip(df["longitude"], df["latitude"])]
    gdf = gpd.GeoDataFrame(df, geometry=geometry, crs="EPSG:4326")
    return gdf


def main():
    parser = argparse.ArgumentParser(description="Compute distances to metro stations")
    parser.add_argument(
        "--listings", type=str, default="data/processed/listings_clean.csv",
        help="Input listings CSV path"
    )
    parser.add_argument(
        "--stations", type=str, default="data/metro_stations.csv",
        help="Metro stations CSV path"
    )
    parser.add_argument(
        "--output", type=str, default="data/processed/listings_with_distance.csv",
        help="Output CSV path"
    )
    parser.add_argument(
        "--radius", type=float, default=MAX_DISTANCE_M,
        help="Maximum distance from station in meters"
    )
    args = parser.parse_args()

    project_root = Path(__file__).parent.parent
    listings_path = project_root / args.listings
    stations_path = project_root / args.stations
    output_path = project_root / args.output

    print(f"Loading listings from {listings_path}")
    listings_df = load_listings(listings_path)
    print(f"Loaded {len(listings_df)} listings")

    print(f"Loading stations from {stations_path}")
    stations_df = load_stations(stations_path)
    print(f"Loaded {len(stations_df)} stations")

    print("Computing distances to nearest stations...")
    df_with_distances = compute_distances(listings_df, stations_df)

    print(f"Filtering to {args.radius}m radius...")
    filtered_df = filter_by_radius(df_with_distances, args.radius)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    filtered_df.to_csv(output_path, index=False)
    print(f"Saved {len(filtered_df)} listings to {output_path}")


if __name__ == "__main__":
    main()
