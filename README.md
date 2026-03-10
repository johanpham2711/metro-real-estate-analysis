# Metro Real Estate Analysis

Analyze real estate prices around metro stations along the Cat Linh - Ha Dong metro line in Hanoi.

## Project Structure

```
metro-real-estate-analysis/
├── data/
│   ├── metro_stations.csv              # 12 station coordinates
│   ├── raw/listings.csv                # Raw scraped/generated data
│   └── processed/
│       ├── listings_clean.csv          # Cleaned and geocoded
│       └── listings_with_distance.csv  # Final filtered data
├── scripts/
│   ├── crawl_batdongsan.py             # Web scraper + sample generator
│   ├── clean_data.py                   # PII removal, normalization
│   ├── geocode.py                      # Address geocoding
│   └── distance_analysis.py            # Distance calculation + filtering
├── analysis/
│   └── price_statistics.py             # Price aggregations
├── visualization/
│   ├── heatmap.py                      # Folium heatmap generator
│   └── heatmap.html                    # Generated heatmap
├── dashboard/
│   └── app.py                          # Streamlit dashboard
├── requirements.txt
└── run_pipeline.py                     # Pipeline orchestrator
```

## Setup

```bash
pip install -r requirements.txt
```

## Usage

### Run Full Pipeline (with sample data)

```bash
python run_pipeline.py --sample
```

This generates 200 sample listings, processes them, and creates visualizations.

### Run Full Pipeline (with web scraping)

```bash
python run_pipeline.py
```

This scrapes real data from Batdongsan.com.

### Run Individual Steps

```bash
# Generate sample data
python scripts/crawl_batdongsan.py --sample --count 200

# Clean data
python scripts/clean_data.py

# Geocode addresses
python scripts/geocode.py

# Calculate distances and filter
python scripts/distance_analysis.py

# Generate heatmap
python visualization/heatmap.py

# View statistics
python analysis/price_statistics.py
```

### Launch Dashboard

```bash
streamlit run dashboard/app.py
```

## Features

- **Web Scraper**: Collects property listings from Batdongsan.com with PII removal
- **Sample Data Generator**: Creates realistic synthetic data for development
- **Data Cleaning**: Price normalization, deduplication, outlier removal
- **Geocoding**: Address-to-coordinates conversion with local caching
- **Distance Analysis**: Haversine distance to nearest metro station
- **500m Filter**: Keeps only listings within 500m of stations
- **Price Heatmap**: Interactive Folium map with price density visualization
- **Streamlit Dashboard**: Station filtering, statistics, charts

## Metro Stations

The analysis covers 12 stations on the Cat Linh - Ha Dong line:

1. Cat Linh
2. La Thanh
3. Thai Ha
4. Lang
5. Thuong Dinh
6. Vanh Dai 3
7. Phung Khoang
8. Van Quan
9. Ha Dong
10. La Khe
11. Van Khe
12. Yen Nghia

## Output

- `data/processed/listings_with_distance.csv` - Final dataset
- `visualization/heatmap.html` - Standalone heatmap file
- Streamlit dashboard with interactive filtering and charts
