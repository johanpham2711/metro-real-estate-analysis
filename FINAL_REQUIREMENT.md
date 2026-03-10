# Metro Real Estate Price Analysis – Cat Linh Hà Đông

## 1. Project Overview

This project analyzes **real estate price distribution around metro stations** along the **Cat Linh – Ha Dong metro line in Hanoi**.

The goal is to understand how property prices vary depending on **distance to metro stations** and visualize the data through **heatmaps and dashboards**.

This is a **data analysis project using Python + GIS**.

---

## 2. Objectives

The project has three main objectives:

1. **Generate a heatmap of real estate prices within 500m of each metro station**
2. **Collect property listing data from Batdongsan.com**
3. **Build a dashboard to explore property prices around metro stations**

---

## 3. Geographic Scope

Study area:
**Cat Linh – Ha Dong metro line**

Stations included:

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

Analysis radius:

* 500 meters around each station

---

## 4. Data Sources

### 4.1 Property Listings

Source:

Batdongsan.com (web scraping)

Fields required:

* title
* price
* price_per_m2
* area
* property_type
* address
* district
* listing_date
* latitude
* longitude

Important:

Personal information must be removed.

Do not store:

* phone number
* seller name
* email

---

### 4.2 Metro Station Data

A dataset containing station coordinates.

Example format:

```
station_name
latitude
longitude
```

File format:

```
data/metro_stations.csv
```

---

## 5. Data Processing

Steps:

1. Scrape property listings
2. Clean and normalize price data
3. Convert addresses to coordinates if needed (geocoding)
4. Remove duplicates
5. Calculate distance from each listing to the nearest metro station
6. Filter listings within **500m radius**

---

## 6. Analysis

### Price Distribution

Calculate:

* average price per m²
* median price per m²
* listing count

Group by:

* metro station
* distance to station

---

## 7. Visualization

### Heatmap

Generate a geographic heatmap showing:

* property price density
* listings around metro stations

Library options:

* Folium
* Kepler.gl
* Plotly Mapbox

---

### Dashboard

Build a simple dashboard allowing users to:

* select metro station
* view listings within 500m
* see price statistics
* view heatmap

Suggested tool:

Streamlit

---

## 8. Tech Stack

Python ecosystem.

Recommended libraries:

```
pandas
geopandas
requests
beautifulsoup4
folium
streamlit
scikit-learn
shapely
```

Optional:

```
kepler.gl
plotly
```

---

## 9. Project Structure

```
metro_real_estate_analysis/

data/
raw/
processed/

scripts/
crawl_batdongsan.py
clean_data.py
geocode.py
distance_analysis.py

analysis/
price_statistics.py

visualization/
heatmap.py

dashboard/
app.py

notebooks/
exploration.ipynb
```

---

## 10. Expected Output

1. Clean dataset of property listings
2. Heatmap visualization of property prices
3. Statistics of price per metro station
4. Interactive dashboard

---

## 11. Constraints

* Must anonymize personal information
* Focus only on listings near the Cat Linh – Ha Dong line
* Keep the pipeline simple and reproducible
