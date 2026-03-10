import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.crawl_batdongsan import generate_sample_data, scrape_all, save_to_csv
from scripts.clean_data import clean_data
from scripts.geocode import geocode_dataframe, load_cache, save_cache, CACHE_FILE
from scripts.distance_analysis import (
    load_stations,
    load_listings,
    compute_distances,
    filter_by_radius,
)
from visualization.heatmap import create_heatmap
from analysis.price_statistics import (
    compute_station_statistics,
    compute_distance_band_statistics,
    get_summary_statistics,
)

import pandas as pd


def run_pipeline(sample: bool = True, count: int = 200):
    print("=" * 60)
    print("Metro Real Estate Analysis Pipeline")
    print("=" * 60)

    raw_path = PROJECT_ROOT / "data" / "raw" / "listings.csv"
    clean_path = PROJECT_ROOT / "data" / "processed" / "listings_clean.csv"
    final_path = PROJECT_ROOT / "data" / "processed" / "listings_with_distance.csv"
    stations_path = PROJECT_ROOT / "data" / "metro_stations.csv"
    heatmap_path = PROJECT_ROOT / "visualization" / "heatmap.html"
    cache_path = PROJECT_ROOT / "data" / CACHE_FILE

    print("\n[1/6] Data Collection")
    print("-" * 40)
    if sample:
        print(f"Generating {count} sample listings...")
        listings = generate_sample_data(count)
    else:
        print("Scraping Batdongsan.com...")
        listings = scrape_all()
    save_to_csv(listings, raw_path)

    print("\n[2/6] Data Cleaning")
    print("-" * 40)
    cleaned_df = clean_data(raw_path, clean_path)

    print("\n[3/6] Geocoding")
    print("-" * 40)
    cleaned_df = pd.read_csv(clean_path)
    geocoded_df = geocode_dataframe(cleaned_df, cache_path)
    geocoded_df.to_csv(clean_path, index=False)
    print(f"Geocoding complete. Data saved to {clean_path}")

    print("\n[4/6] Distance Analysis")
    print("-" * 40)
    listings_df = load_listings(clean_path)
    stations_df = load_stations(stations_path)
    print(f"Loaded {len(listings_df)} listings and {len(stations_df)} stations")

    df_with_distances = compute_distances(listings_df, stations_df)
    filtered_df = filter_by_radius(df_with_distances)
    filtered_df.to_csv(final_path, index=False)
    print(f"Saved {len(filtered_df)} filtered listings to {final_path}")

    print("\n[5/6] Price Statistics")
    print("-" * 40)
    summary = get_summary_statistics(filtered_df)
    print(f"Total listings: {summary['total_listings']}")
    print(f"Stations covered: {summary['total_stations']}")
    print(f"Avg price/m²: {summary['avg_price_per_m2']:,} VND")
    print(f"Median price/m²: {summary['median_price_per_m2']:,} VND")

    station_stats = compute_station_statistics(filtered_df)
    print("\nTop 5 stations by price:")
    for _, row in station_stats.head(5).iterrows():
        print(f"  {row['nearest_station']}: {row['avg_price_per_m2'] / 1_000_000:.1f}M VND/m²")

    print("\n[6/6] Heatmap Generation")
    print("-" * 40)
    create_heatmap(stations_df, filtered_df, heatmap_path)

    print("\n" + "=" * 60)
    print("Pipeline Complete!")
    print("=" * 60)
    print(f"\nOutput files:")
    print(f"  - Raw data: {raw_path}")
    print(f"  - Cleaned data: {clean_path}")
    print(f"  - Final data: {final_path}")
    print(f"  - Heatmap: {heatmap_path}")
    print(f"\nTo view the dashboard, run:")
    print(f"  streamlit run dashboard/app.py")


def main():
    parser = argparse.ArgumentParser(
        description="Run the Metro Real Estate Analysis pipeline"
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Use generated sample data instead of scraping"
    )
    parser.add_argument(
        "--count",
        type=int,
        default=200,
        help="Number of sample listings to generate (default: 200)"
    )
    args = parser.parse_args()

    run_pipeline(sample=args.sample, count=args.count)


if __name__ == "__main__":
    main()
