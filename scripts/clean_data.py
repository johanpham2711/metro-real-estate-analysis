import argparse
import hashlib
import re
from pathlib import Path

import pandas as pd

PHONE_PATTERN = re.compile(r"0\d{9,10}")
EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

MIN_PRICE_PER_M2 = 10_000_000
MAX_PRICE_PER_M2 = 500_000_000


def strip_pii(text: str) -> str:
    if pd.isna(text) or not isinstance(text, str):
        return text
    text = PHONE_PATTERN.sub("", text)
    text = EMAIL_PATTERN.sub("", text)
    return text.strip()


def parse_price(price_str: str) -> float | None:
    if pd.isna(price_str) or not isinstance(price_str, str):
        return None

    price_str = price_str.lower().strip()
    price_str = price_str.replace(",", ".").replace(" ", "")

    try:
        if "tỷ" in price_str or "ty" in price_str:
            num = re.search(r"([\d.]+)", price_str)
            if num:
                return float(num.group(1)) * 1_000_000_000
        elif "triệu" in price_str or "trieu" in price_str:
            num = re.search(r"([\d.]+)", price_str)
            if num:
                return float(num.group(1)) * 1_000_000
        else:
            num = re.search(r"([\d.]+)", price_str)
            if num:
                return float(num.group(1))
    except ValueError:
        pass

    return None


def parse_area(area_str: str) -> float | None:
    if pd.isna(area_str) or not isinstance(area_str, str):
        return None

    try:
        num = re.search(r"([\d.]+)", area_str)
        if num:
            return float(num.group(1))
    except ValueError:
        pass

    return None


def parse_price_per_m2(price_per_m2_str: str) -> float | None:
    if pd.isna(price_per_m2_str) or not isinstance(price_per_m2_str, str):
        return None

    price_per_m2_str = price_per_m2_str.lower().strip()

    try:
        if "triệu/m" in price_per_m2_str or "trieu/m" in price_per_m2_str:
            num = re.search(r"([\d.]+)", price_per_m2_str)
            if num:
                return float(num.group(1)) * 1_000_000
        else:
            num = re.search(r"([\d.]+)", price_per_m2_str)
            if num:
                return float(num.group(1))
    except ValueError:
        pass

    return None


def create_dedup_hash(row: pd.Series) -> str:
    key = f"{row.get('title', '')}|{row.get('address', '')}"
    return hashlib.md5(key.encode()).hexdigest()


def clean_data(input_path: Path, output_path: Path) -> pd.DataFrame:
    print(f"Reading raw data from {input_path}")
    df = pd.read_csv(input_path, dtype=str)
    initial_count = len(df)
    print(f"Loaded {initial_count} listings")

    for col in ["title", "address"]:
        if col in df.columns:
            df[col] = df[col].apply(strip_pii)

    df["price_vnd"] = df["price"].apply(parse_price)
    df["area_m2"] = df["area"].apply(parse_area)
    df["price_per_m2_vnd"] = df["price_per_m2"].apply(parse_price_per_m2)

    missing_price = df["price_vnd"].isna()
    missing_area = df["area_m2"].isna()
    has_price_per_m2 = df["price_per_m2_vnd"].notna()

    can_compute = missing_price & ~missing_area & has_price_per_m2
    df.loc[can_compute, "price_vnd"] = df.loc[can_compute, "area_m2"] * df.loc[can_compute, "price_per_m2_vnd"]

    has_price_area = df["price_vnd"].notna() & df["area_m2"].notna() & (df["area_m2"] > 0)
    missing_ppm2 = df["price_per_m2_vnd"].isna()
    df.loc[has_price_area & missing_ppm2, "price_per_m2_vnd"] = (
        df.loc[has_price_area & missing_ppm2, "price_vnd"] / df.loc[has_price_area & missing_ppm2, "area_m2"]
    )

    df["dedup_hash"] = df.apply(create_dedup_hash, axis=1)
    df = df.drop_duplicates(subset=["dedup_hash"], keep="first")
    dedup_count = len(df)
    print(f"After deduplication: {dedup_count} listings ({initial_count - dedup_count} duplicates removed)")

    before_filter = len(df)
    df = df[df["price_vnd"].notna() & df["area_m2"].notna()]
    print(f"After removing missing price/area: {len(df)} listings ({before_filter - len(df)} removed)")

    before_outlier = len(df)
    df = df[
        (df["price_per_m2_vnd"] >= MIN_PRICE_PER_M2) &
        (df["price_per_m2_vnd"] <= MAX_PRICE_PER_M2)
    ]
    print(f"After removing outliers: {len(df)} listings ({before_outlier - len(df)} removed)")

    output_columns = [
        "title", "price_vnd", "price_per_m2_vnd", "area_m2", "property_type",
        "address", "district", "listing_date", "latitude", "longitude"
    ]
    existing_columns = [c for c in output_columns if c in df.columns]
    df = df[existing_columns]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"Saved cleaned data to {output_path}")

    return df


def main():
    parser = argparse.ArgumentParser(description="Clean and normalize property listing data")
    parser.add_argument("--input", type=str, default="data/raw/listings.csv", help="Input CSV path")
    parser.add_argument("--output", type=str, default="data/processed/listings_clean.csv", help="Output CSV path")
    args = parser.parse_args()

    project_root = Path(__file__).parent.parent
    input_path = project_root / args.input
    output_path = project_root / args.output

    clean_data(input_path, output_path)


if __name__ == "__main__":
    main()
