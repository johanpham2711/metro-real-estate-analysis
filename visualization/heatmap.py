import argparse
from pathlib import Path

import pandas as pd
import folium
from folium.plugins import HeatMap

BUFFER_RADIUS_M = 500
DEFAULT_ZOOM = 13


def load_stations(stations_path: Path) -> pd.DataFrame:
    return pd.read_csv(stations_path)


def load_listings(listings_path: Path) -> pd.DataFrame:
    return pd.read_csv(listings_path)


def get_map_center(stations_df: pd.DataFrame) -> tuple[float, float]:
    center_lat = stations_df["latitude"].mean()
    center_lng = stations_df["longitude"].mean()
    return center_lat, center_lng


def create_base_map(center: tuple[float, float], zoom: int = DEFAULT_ZOOM) -> folium.Map:
    m = folium.Map(
        location=center,
        zoom_start=zoom,
        tiles="cartodbpositron",
    )
    return m


def add_station_markers(m: folium.Map, stations_df: pd.DataFrame) -> folium.Map:
    for _, station in stations_df.iterrows():
        folium.CircleMarker(
            location=[station["latitude"], station["longitude"]],
            radius=8,
            color="#1a73e8",
            fill=True,
            fill_color="#1a73e8",
            fill_opacity=0.8,
            popup=folium.Popup(
                f"<b>{station['station_name']}</b><br>Metro Station",
                max_width=200
            ),
            tooltip=station["station_name"],
        ).add_to(m)

    return m


def add_buffer_circles(m: folium.Map, stations_df: pd.DataFrame, radius_m: int = BUFFER_RADIUS_M) -> folium.Map:
    for _, station in stations_df.iterrows():
        folium.Circle(
            location=[station["latitude"], station["longitude"]],
            radius=radius_m,
            color="#1a73e8",
            fill=True,
            fill_color="#1a73e8",
            fill_opacity=0.1,
            weight=1,
        ).add_to(m)

    return m


def add_heatmap_layer(m: folium.Map, listings_df: pd.DataFrame) -> folium.Map:
    max_price = listings_df["price_per_m2_vnd"].max()
    min_price = listings_df["price_per_m2_vnd"].min()

    heat_data = []
    for _, listing in listings_df.iterrows():
        lat = listing["latitude"]
        lng = listing["longitude"]
        price = listing["price_per_m2_vnd"]

        normalized_weight = (price - min_price) / (max_price - min_price) if max_price > min_price else 0.5
        weight = 0.3 + normalized_weight * 0.7

        heat_data.append([lat, lng, weight])

    HeatMap(
        heat_data,
        min_opacity=0.4,
        radius=25,
        blur=15,
        gradient={
            0.4: "blue",
            0.6: "lime",
            0.8: "orange",
            1.0: "red"
        }
    ).add_to(m)

    return m


def add_listing_markers(m: folium.Map, listings_df: pd.DataFrame) -> folium.Map:
    listing_group = folium.FeatureGroup(name="Listings", show=False)

    for _, listing in listings_df.iterrows():
        price_m = listing["price_per_m2_vnd"] / 1_000_000

        folium.CircleMarker(
            location=[listing["latitude"], listing["longitude"]],
            radius=4,
            color="#ff5722",
            fill=True,
            fill_color="#ff5722",
            fill_opacity=0.6,
            popup=folium.Popup(
                f"<b>{listing.get('title', 'Property')[:50]}</b><br>"
                f"Price/m²: {price_m:.1f}M VND<br>"
                f"Area: {listing.get('area_m2', 'N/A')} m²<br>"
                f"Type: {listing.get('property_type', 'N/A')}<br>"
                f"Station: {listing.get('nearest_station', 'N/A')}<br>"
                f"Distance: {listing.get('distance_to_nearest_m', 0):.0f}m",
                max_width=300
            ),
        ).add_to(listing_group)

    listing_group.add_to(m)
    return m


def add_legend(m: folium.Map) -> folium.Map:
    legend_html = """
    <div style="position: fixed; bottom: 50px; left: 50px; z-index: 1000;
                background-color: white; padding: 10px; border: 2px solid gray;
                border-radius: 5px; font-size: 12px;">
        <b>Price per m² (VND)</b><br>
        <i style="background: red; width: 18px; height: 10px; display: inline-block;"></i> High<br>
        <i style="background: orange; width: 18px; height: 10px; display: inline-block;"></i> Medium-High<br>
        <i style="background: lime; width: 18px; height: 10px; display: inline-block;"></i> Medium<br>
        <i style="background: blue; width: 18px; height: 10px; display: inline-block;"></i> Low<br>
        <br>
        <i style="background: #1a73e8; width: 10px; height: 10px; display: inline-block; border-radius: 50%;"></i> Metro Station<br>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))
    return m


def create_heatmap(
    stations_df: pd.DataFrame,
    listings_df: pd.DataFrame,
    output_path: Path | None = None
) -> folium.Map:
    center = get_map_center(stations_df)
    m = create_base_map(center)

    m = add_buffer_circles(m, stations_df)
    m = add_heatmap_layer(m, listings_df)
    m = add_station_markers(m, stations_df)
    m = add_listing_markers(m, listings_df)
    m = add_legend(m)

    folium.LayerControl().add_to(m)

    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        m.save(str(output_path))
        print(f"Saved heatmap to {output_path}")

    return m


def main():
    parser = argparse.ArgumentParser(description="Generate price heatmap")
    parser.add_argument(
        "--listings", type=str, default="data/processed/listings_with_distance.csv",
        help="Input listings CSV path"
    )
    parser.add_argument(
        "--stations", type=str, default="data/metro_stations.csv",
        help="Metro stations CSV path"
    )
    parser.add_argument(
        "--output", type=str, default="visualization/heatmap.html",
        help="Output HTML path"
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

    create_heatmap(stations_df, listings_df, output_path)


if __name__ == "__main__":
    main()
