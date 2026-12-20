import os
import sys
import pandas as pd


def main() -> None:
    year_month = sys.argv[1] if len(sys.argv) > 1 else "2025-01"
    raw_path = os.path.join("data", "raw", f"yellow_tripdata_{year_month}.parquet")
    lookup_path = os.path.join("data", "raw", "taxi_zone_lookup.csv")

    df = pd.read_parquet(raw_path)
    zones = pd.read_csv(lookup_path)
    total = len(df)

    duration_min = (
        pd.to_datetime(df["tpep_dropoff_datetime"]) - pd.to_datetime(df["tpep_pickup_datetime"])
    ).dt.total_seconds() / 60.0

    rules = {
        "invalid_fare_or_total (<=0)": (df["fare_amount"] <= 0) | (df["total_amount"] <= 0),
        "invalid_distance (<=0 or >=200)": (df["trip_distance"] <= 0) | (df["trip_distance"] >= 200),
        "invalid_duration (<1 or >300 min)": (duration_min < 1) | (duration_min > 300),
        "missing_zone_id": df["PULocationID"].isna() | df["DOLocationID"].isna(),
    }

    print(f"Dataset: {year_month} | Raw rows: {total:,}")
    for name, mask in rules.items():
        cnt = int(mask.fillna(False).sum())
        print(f"  Flagged [{name}]: {cnt:,} ({cnt / total * 100:.2f}%)")

    any_bad = pd.Series(False, index=df.index)
    for mask in rules.values():
        any_bad = any_bad | mask.fillna(False)

    clean = df[~any_bad].copy()
    clean = clean.merge(
        zones[["LocationID", "Borough", "Zone"]],
        left_on="PULocationID",
        right_on="LocationID",
        how="left",
    )

    print(f"\nClean rows remaining: {len(clean):,} ({len(clean) / total * 100:.2f}%)")
    print("\nTop 5 Pickup Boroughs (Clean Trips):")
    print(clean["Borough"].fillna("Unknown").value_counts().head(5).to_string())

    if "cbd_congestion_fee" in clean.columns:
        print("\nCongestion Fee (> 0) Share on Clean Trips:")
        print(f"  Trips with cbd_congestion_fee > 0: {(clean['cbd_congestion_fee'].fillna(0) > 0).mean() * 100:.2f}%")


if __name__ == "__main__":
    main()
