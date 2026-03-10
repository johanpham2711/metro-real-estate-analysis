import argparse
import csv
import hashlib
import random
import re
import time
from datetime import datetime, timedelta
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://batdongsan.com.vn"
SEARCH_URL = f"{BASE_URL}/ban-nha"

DISTRICTS = ["dong-da", "ha-dong", "thanh-xuan", "nam-tu-liem"]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
}

PHONE_PATTERN = re.compile(r"0\d{9,10}")
EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

OUTPUT_FIELDS = [
    "title", "price", "price_per_m2", "area", "property_type",
    "address", "district", "listing_date", "latitude", "longitude"
]


def strip_pii(text: str) -> str:
    if not text:
        return text
    text = PHONE_PATTERN.sub("", text)
    text = EMAIL_PATTERN.sub("", text)
    return text.strip()


def parse_listing_card(card) -> dict | None:
    try:
        title_elem = card.select_one(".js__card-title")
        if not title_elem:
            return None
        title = strip_pii(title_elem.get_text(strip=True))

        price_elem = card.select_one(".re__card-config-price")
        price_text = price_elem.get_text(strip=True) if price_elem else ""

        area_elem = card.select_one(".re__card-config-area")
        area_text = area_elem.get_text(strip=True) if area_elem else ""

        price_per_m2_elem = card.select_one(".re__card-config-price_per_m2")
        price_per_m2_text = price_per_m2_elem.get_text(strip=True) if price_per_m2_elem else ""

        address_elem = card.select_one(".re__card-location")
        address = strip_pii(address_elem.get_text(strip=True)) if address_elem else ""

        return {
            "title": title,
            "price": price_text,
            "price_per_m2": price_per_m2_text,
            "area": area_text,
            "property_type": "house",
            "address": address,
            "district": "",
            "listing_date": datetime.now().strftime("%Y-%m-%d"),
            "latitude": "",
            "longitude": "",
        }
    except Exception:
        return None


def scrape_district(district: str, max_pages: int = 3) -> list[dict]:
    listings = []
    for page in range(1, max_pages + 1):
        url = f"{SEARCH_URL}/{district}" if page == 1 else f"{SEARCH_URL}/{district}/p{page}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=30)
            resp.raise_for_status()
        except requests.RequestException as e:
            print(f"Error fetching {url}: {e}")
            continue

        soup = BeautifulSoup(resp.text, "lxml")
        cards = soup.select(".js__card")

        for card in cards:
            listing = parse_listing_card(card)
            if listing:
                listing["district"] = district.replace("-", " ").title()
                listings.append(listing)

        print(f"Scraped {len(cards)} listings from {url}")
        time.sleep(random.uniform(2.0, 4.0))

    return listings


def scrape_all(max_pages_per_district: int = 2) -> list[dict]:
    all_listings = []
    for district in DISTRICTS:
        print(f"Scraping district: {district}")
        listings = scrape_district(district, max_pages_per_district)
        all_listings.extend(listings)
        time.sleep(random.uniform(3.0, 5.0))
    return all_listings


def generate_sample_data(num_listings: int = 200) -> list[dict]:
    random.seed(42)

    stations = [
        ("Cat Linh", 21.0285, 105.8333, "Dong Da"),
        ("La Thanh", 21.0225, 105.8250, "Dong Da"),
        ("Thai Ha", 21.0138, 105.8220, "Dong Da"),
        ("Lang", 21.0072, 105.8185, "Thanh Xuan"),
        ("Thuong Dinh", 21.0005, 105.8130, "Thanh Xuan"),
        ("Vanh Dai 3", 20.9920, 105.8055, "Thanh Xuan"),
        ("Phung Khoang", 20.9855, 105.7985, "Nam Tu Liem"),
        ("Van Quan", 20.9750, 105.7870, "Ha Dong"),
        ("Ha Dong", 20.9710, 105.7780, "Ha Dong"),
        ("La Khe", 20.9670, 105.7700, "Ha Dong"),
        ("Van Khe", 20.9630, 105.7650, "Ha Dong"),
        ("Yen Nghia", 20.9580, 105.7530, "Ha Dong"),
    ]

    property_types = ["house", "apartment", "townhouse", "land", "villa"]
    street_prefixes = ["Ngo", "Pho", "Duong", "Hem"]
    street_names = [
        "Nguyen Trai", "Quang Trung", "Le Van Luong", "Tran Phu",
        "Hoang Dao Thuy", "Nguyen Xi", "To Hieu", "Pham Van Dong",
        "Khuat Duy Tien", "Le Thanh Nghi", "Truong Chinh", "Thai Ha"
    ]

    listings = []
    base_date = datetime.now()

    for i in range(num_listings):
        station = random.choice(stations)
        station_name, base_lat, base_lng, district = station

        offset_lat = random.uniform(-0.004, 0.004)
        offset_lng = random.uniform(-0.004, 0.004)
        lat = base_lat + offset_lat
        lng = base_lng + offset_lng

        area = random.randint(30, 200)
        base_price_per_m2 = random.randint(50, 200) * 1_000_000

        distance_factor = abs(offset_lat * 111000) + abs(offset_lng * 111000 * 0.85)
        price_adjustment = 1 - (distance_factor / 1000) * 0.1
        price_per_m2 = int(base_price_per_m2 * max(0.7, price_adjustment))

        total_price = area * price_per_m2
        price_str = f"{total_price / 1_000_000_000:.1f} tỷ" if total_price >= 1_000_000_000 else f"{total_price / 1_000_000:.0f} triệu"

        prop_type = random.choice(property_types)
        street = f"{random.choice(street_prefixes)} {random.choice(street_names)}"
        address = f"{random.randint(1, 200)} {street}, {district}, Hà Nội"

        listing_date = base_date - timedelta(days=random.randint(0, 90))

        title = f"Bán {prop_type} {street}, {district}, {area}m2"

        listings.append({
            "title": title,
            "price": price_str,
            "price_per_m2": f"{price_per_m2 / 1_000_000:.0f} triệu/m²",
            "area": f"{area} m²",
            "property_type": prop_type,
            "address": address,
            "district": district,
            "listing_date": listing_date.strftime("%Y-%m-%d"),
            "latitude": f"{lat:.6f}",
            "longitude": f"{lng:.6f}",
        })

    return listings


def save_to_csv(listings: list[dict], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=OUTPUT_FIELDS)
        writer.writeheader()
        writer.writerows(listings)
    print(f"Saved {len(listings)} listings to {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Crawl property listings from Batdongsan.com")
    parser.add_argument("--sample", action="store_true", help="Generate sample data instead of scraping")
    parser.add_argument("--output", type=str, default="data/raw/listings.csv", help="Output CSV path")
    parser.add_argument("--count", type=int, default=200, help="Number of sample listings to generate")
    args = parser.parse_args()

    project_root = Path(__file__).parent.parent
    output_path = project_root / args.output

    if args.sample:
        print(f"Generating {args.count} sample listings...")
        listings = generate_sample_data(args.count)
    else:
        print("Scraping Batdongsan.com...")
        listings = scrape_all()

    save_to_csv(listings, output_path)


if __name__ == "__main__":
    main()
