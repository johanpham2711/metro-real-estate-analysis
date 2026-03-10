import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st
import pandas as pd
from streamlit_folium import st_folium

from visualization.heatmap import create_heatmap, load_stations, load_listings
from analysis.price_statistics import (
    compute_station_statistics,
    compute_distance_band_statistics,
    compute_property_type_statistics,
    get_summary_statistics,
)

PROJECT_ROOT = Path(__file__).parent.parent
LISTINGS_PATH = PROJECT_ROOT / "data" / "processed" / "listings_with_distance.csv"
STATIONS_PATH = PROJECT_ROOT / "data" / "metro_stations.csv"


st.set_page_config(
    page_title="Metro Real Estate Analysis",
    page_icon="🚇",
    layout="wide",
)


@st.cache_data
def load_data():
    listings_df = load_listings(LISTINGS_PATH)
    stations_df = load_stations(STATIONS_PATH)
    return listings_df, stations_df


def main():
    st.title("Metro Real Estate Analysis")
    st.markdown("**Cat Linh - Ha Dong Metro Line** | Property prices within 500m of stations")

    if not LISTINGS_PATH.exists():
        st.error(f"Data file not found: {LISTINGS_PATH}")
        st.info("Run the pipeline first: `python run_pipeline.py --sample`")
        return

    listings_df, stations_df = load_data()

    with st.sidebar:
        st.header("Filters")

        station_options = ["All Stations"] + sorted(listings_df["nearest_station"].unique().tolist())
        selected_station = st.selectbox("Metro Station", station_options)

        property_types = ["All Types"] + sorted(listings_df["property_type"].unique().tolist())
        selected_type = st.selectbox("Property Type", property_types)

        price_range = st.slider(
            "Price per m² (Million VND)",
            min_value=int(listings_df["price_per_m2_vnd"].min() / 1_000_000),
            max_value=int(listings_df["price_per_m2_vnd"].max() / 1_000_000),
            value=(
                int(listings_df["price_per_m2_vnd"].min() / 1_000_000),
                int(listings_df["price_per_m2_vnd"].max() / 1_000_000)
            ),
        )

    filtered_df = listings_df.copy()

    if selected_station != "All Stations":
        filtered_df = filtered_df[filtered_df["nearest_station"] == selected_station]

    if selected_type != "All Types":
        filtered_df = filtered_df[filtered_df["property_type"] == selected_type]

    filtered_df = filtered_df[
        (filtered_df["price_per_m2_vnd"] >= price_range[0] * 1_000_000) &
        (filtered_df["price_per_m2_vnd"] <= price_range[1] * 1_000_000)
    ]

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Listings", f"{len(filtered_df):,}")

    with col2:
        avg_price = filtered_df["price_per_m2_vnd"].mean() / 1_000_000
        st.metric("Avg Price/m²", f"{avg_price:.1f}M VND")

    with col3:
        median_price = filtered_df["price_per_m2_vnd"].median() / 1_000_000
        st.metric("Median Price/m²", f"{median_price:.1f}M VND")

    with col4:
        avg_area = filtered_df["area_m2"].mean()
        st.metric("Avg Area", f"{avg_area:.1f} m²")

    st.subheader("Price Heatmap")
    heatmap = create_heatmap(stations_df, filtered_df)
    st_folium(heatmap, width=None, height=500, returned_objects=[])

    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Price by Station")
        station_stats = compute_station_statistics(filtered_df)

        chart_data = station_stats[["nearest_station", "avg_price_per_m2"]].copy()
        chart_data["avg_price_m"] = chart_data["avg_price_per_m2"] / 1_000_000
        chart_data = chart_data.sort_values("avg_price_m", ascending=True)

        st.bar_chart(
            chart_data.set_index("nearest_station")["avg_price_m"],
            horizontal=True,
        )

    with col_right:
        st.subheader("Price vs Distance")
        scatter_data = filtered_df[["distance_to_nearest_m", "price_per_m2_vnd"]].copy()
        scatter_data["price_m"] = scatter_data["price_per_m2_vnd"] / 1_000_000

        st.scatter_chart(
            scatter_data,
            x="distance_to_nearest_m",
            y="price_m",
        )

    st.subheader("Statistics by Distance Band")
    band_stats = compute_distance_band_statistics(filtered_df)
    band_stats["avg_price_m"] = band_stats["avg_price_per_m2"] / 1_000_000
    band_stats["median_price_m"] = band_stats["median_price_per_m2"] / 1_000_000

    st.dataframe(
        band_stats[["distance_band", "listing_count", "avg_price_m", "median_price_m"]].rename(columns={
            "distance_band": "Distance Band",
            "listing_count": "Listings",
            "avg_price_m": "Avg Price (M VND/m²)",
            "median_price_m": "Median Price (M VND/m²)",
        }),
        use_container_width=True,
        hide_index=True,
    )

    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("Statistics by Station")
        station_display = station_stats.copy()
        station_display["avg_price_m"] = station_display["avg_price_per_m2"] / 1_000_000
        station_display["median_price_m"] = station_display["median_price_per_m2"] / 1_000_000

        st.dataframe(
            station_display[["nearest_station", "listing_count", "avg_price_m", "median_price_m", "avg_area"]].rename(columns={
                "nearest_station": "Station",
                "listing_count": "Listings",
                "avg_price_m": "Avg Price (M VND/m²)",
                "median_price_m": "Median (M VND/m²)",
                "avg_area": "Avg Area (m²)",
            }),
            use_container_width=True,
            hide_index=True,
        )

    with col_b:
        st.subheader("Statistics by Property Type")
        type_stats = compute_property_type_statistics(filtered_df)
        type_stats["avg_price_m"] = type_stats["avg_price_per_m2"] / 1_000_000
        type_stats["median_price_m"] = type_stats["median_price_per_m2"] / 1_000_000

        st.dataframe(
            type_stats[["property_type", "listing_count", "avg_price_m", "median_price_m"]].rename(columns={
                "property_type": "Property Type",
                "listing_count": "Listings",
                "avg_price_m": "Avg Price (M VND/m²)",
                "median_price_m": "Median (M VND/m²)",
            }),
            use_container_width=True,
            hide_index=True,
        )

    with st.expander("View Raw Data"):
        display_df = filtered_df.copy()
        display_df["price_m"] = display_df["price_per_m2_vnd"] / 1_000_000

        st.dataframe(
            display_df[[
                "title", "property_type", "area_m2", "price_m",
                "nearest_station", "distance_to_nearest_m", "district"
            ]].rename(columns={
                "title": "Title",
                "property_type": "Type",
                "area_m2": "Area (m²)",
                "price_m": "Price/m² (M VND)",
                "nearest_station": "Station",
                "distance_to_nearest_m": "Distance (m)",
                "district": "District",
            }),
            use_container_width=True,
            hide_index=True,
        )


if __name__ == "__main__":
    main()
