import argparse
from pathlib import Path

import pandas as pd

DISTANCE_BANDS = [
    (0, 100, "0-100m"),
    (100, 200, "100-200m"),
    (200, 300, "200-300m"),
    (300, 400, "300-400m"),
    (400, 500, "400-500m"),
]


def load_data(input_path: Path) -> pd.DataFrame:
    return pd.read_csv(input_path)


def compute_station_statistics(df: pd.DataFrame) -> pd.DataFrame:
    stats = df.groupby("nearest_station").agg(
        listing_count=("price_per_m2_vnd", "count"),
        avg_price_per_m2=("price_per_m2_vnd", "mean"),
        median_price_per_m2=("price_per_m2_vnd", "median"),
        min_price_per_m2=("price_per_m2_vnd", "min"),
        max_price_per_m2=("price_per_m2_vnd", "max"),
        avg_area=("area_m2", "mean"),
        avg_distance=("distance_to_nearest_m", "mean"),
    ).reset_index()

    for col in ["avg_price_per_m2", "median_price_per_m2", "min_price_per_m2", "max_price_per_m2"]:
        stats[col] = stats[col].round(0).astype(int)

    stats["avg_area"] = stats["avg_area"].round(1)
    stats["avg_distance"] = stats["avg_distance"].round(1)

    return stats.sort_values("avg_price_per_m2", ascending=False)


def assign_distance_band(distance: float) -> str:
    for low, high, label in DISTANCE_BANDS:
        if low <= distance < high:
            return label
    return "400-500m"


def compute_distance_band_statistics(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["distance_band"] = df["distance_to_nearest_m"].apply(assign_distance_band)

    stats = df.groupby("distance_band").agg(
        listing_count=("price_per_m2_vnd", "count"),
        avg_price_per_m2=("price_per_m2_vnd", "mean"),
        median_price_per_m2=("price_per_m2_vnd", "median"),
    ).reset_index()

    band_order = [label for _, _, label in DISTANCE_BANDS]
    stats["band_order"] = stats["distance_band"].apply(lambda x: band_order.index(x) if x in band_order else 99)
    stats = stats.sort_values("band_order").drop(columns=["band_order"])

    for col in ["avg_price_per_m2", "median_price_per_m2"]:
        stats[col] = stats[col].round(0).astype(int)

    return stats


def compute_property_type_statistics(df: pd.DataFrame) -> pd.DataFrame:
    stats = df.groupby("property_type").agg(
        listing_count=("price_per_m2_vnd", "count"),
        avg_price_per_m2=("price_per_m2_vnd", "mean"),
        median_price_per_m2=("price_per_m2_vnd", "median"),
    ).reset_index()

    for col in ["avg_price_per_m2", "median_price_per_m2"]:
        stats[col] = stats[col].round(0).astype(int)

    return stats.sort_values("listing_count", ascending=False)


def get_summary_statistics(df: pd.DataFrame) -> dict:
    return {
        "total_listings": len(df),
        "total_stations": df["nearest_station"].nunique(),
        "avg_price_per_m2": int(df["price_per_m2_vnd"].mean()),
        "median_price_per_m2": int(df["price_per_m2_vnd"].median()),
        "avg_area": round(df["area_m2"].mean(), 1),
        "property_types": df["property_type"].nunique(),
    }


def main():
    parser = argparse.ArgumentParser(description="Compute price statistics")
    parser.add_argument(
        "--input", type=str, default="data/processed/listings_with_distance.csv",
        help="Input CSV path"
    )
    args = parser.parse_args()

    project_root = Path(__file__).parent.parent
    input_path = project_root / args.input

    print(f"Loading data from {input_path}")
    df = load_data(input_path)

    print("\n=== Summary Statistics ===")
    summary = get_summary_statistics(df)
    for key, value in summary.items():
        if "price" in key:
            print(f"{key}: {value:,} VND")
        else:
            print(f"{key}: {value}")

    print("\n=== Statistics by Station ===")
    station_stats = compute_station_statistics(df)
    print(station_stats.to_string(index=False))

    print("\n=== Statistics by Distance Band ===")
    band_stats = compute_distance_band_statistics(df)
    print(band_stats.to_string(index=False))

    print("\n=== Statistics by Property Type ===")
    type_stats = compute_property_type_statistics(df)
    print(type_stats.to_string(index=False))


if __name__ == "__main__":
    main()
