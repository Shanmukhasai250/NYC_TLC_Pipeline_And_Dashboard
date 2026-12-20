import json
import os
import sys
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    avg,
    coalesce,
    col,
    count,
    hour,
    lit,
    round as spark_round,
    sum as spark_sum,
    to_date,
    trim,
    unix_timestamp,
    when,
)

DEDUP_KEYS = [
    "VendorID",
    "tpep_pickup_datetime",
    "tpep_dropoff_datetime",
    "PULocationID",
    "DOLocationID",
    "fare_amount",
    "total_amount",
]


def main() -> None:
    year_month = sys.argv[1] if len(sys.argv) > 1 else "2025-01"
    raw_dir = os.getenv("RAW_DIR", "/opt/airflow/data/raw")
    out_dir = os.path.join(os.getenv("PROCESSED_DIR", "/opt/airflow/data/processed"), year_month)
    os.makedirs(out_dir, exist_ok=True)

    parquet_path = os.path.join(raw_dir, f"yellow_tripdata_{year_month}.parquet")
    lookup_path = os.path.join(raw_dir, "taxi_zone_lookup.csv")

    spark = (
        SparkSession.builder
        .appName(f"NYC-TLC-Transform-{year_month}")
        .config("spark.sql.adaptive.enabled", "true")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    df = spark.read.parquet(parquet_path)
    raw_rows = df.count()

    available_keys = [k for k in DEDUP_KEYS if k in df.columns]
    dedup_df = df.dropDuplicates(available_keys) if available_keys else df.dropDuplicates()
    dedup_rows = dedup_df.count()

    zones = spark.read.option("header", "true").csv(lookup_path).select(
        col("LocationID").cast("int").alias("loc_id"),
        when(trim(coalesce(col("Borough"), lit(""))) == "", lit("Unknown"))
        .otherwise(trim(col("Borough")))
        .alias("borough"),
        when(trim(coalesce(col("Zone"), lit(""))) == "", lit("Unknown"))
        .otherwise(trim(col("Zone")))
        .alias("zone"),
    )

    if "cbd_congestion_fee" not in dedup_df.columns:
        dedup_df = dedup_df.withColumn("cbd_congestion_fee", lit(0.0))

    clean_df = (
        dedup_df.withColumn(
            "duration_min",
            (unix_timestamp(col("tpep_dropoff_datetime")) - unix_timestamp(col("tpep_pickup_datetime"))) / 60.0,
        )
        .withColumn("congestion_fee", coalesce(col("cbd_congestion_fee"), lit(0.0)))
        .filter(
            (col("fare_amount") > 0)
            & (col("total_amount") > 0)
            & (col("trip_distance") > 0)
            & (col("trip_distance") < 200)
            & (col("duration_min") >= 1)
            & (col("duration_min") <= 300)
            & (col("PULocationID").isNotNull())
            & (col("DOLocationID").isNotNull())
        )
        .withColumn("pickup_date", to_date(col("tpep_pickup_datetime")))
        .withColumn("pickup_hour", hour(col("tpep_pickup_datetime")))
        .withColumn("is_congestion_trip", col("congestion_fee") > 0)
        .withColumn(
            "tip_pct",
            when(col("fare_amount") > 0, (coalesce(col("tip_amount"), lit(0.0)) / col("fare_amount")) * 100.0).otherwise(0.0),
        )
    )

    clean_rows = clean_df.count()

    pu_zones = zones.select(
        col("loc_id").alias("pu_id"),
        col("borough").alias("pu_borough"),
        col("zone").alias("pu_zone"),
    )
    do_zones = zones.select(
        col("loc_id").alias("do_id"),
        col("borough").alias("do_borough"),
        col("zone").alias("do_zone"),
    )

    enriched = (
        clean_df.join(pu_zones, clean_df.PULocationID == pu_zones.pu_id, "left")
        .join(do_zones, clean_df.DOLocationID == do_zones.do_id, "left")
        .fillna({"pu_borough": "Unknown", "pu_zone": "Unknown", "do_borough": "Unknown", "do_zone": "Unknown"})
    )

    agg_daily = (
        enriched.groupBy("pickup_date", "pickup_hour", col("pu_borough").alias("borough"))
        .agg(
            count("*").alias("trips"),
            spark_round(spark_sum("total_amount"), 2).alias("total_revenue"),
            spark_round(avg("fare_amount"), 2).alias("avg_fare"),
            spark_round(avg("trip_distance"), 2).alias("avg_distance"),
            spark_round(avg("duration_min"), 2).alias("avg_duration_min"),
            spark_round(spark_sum("congestion_fee"), 2).alias("total_congestion_fee"),
        )
        .withColumn("year_month", lit(year_month))
        .select(
            "year_month", "pickup_date", "pickup_hour", "borough",
            "trips", "total_revenue", "avg_fare", "avg_distance", "avg_duration_min", "total_congestion_fee",
        )
    )

    agg_routes = (
        enriched.groupBy("pu_borough", "pu_zone", "do_borough", "do_zone")
        .agg(
            count("*").alias("trips"),
            spark_round(spark_sum("total_amount"), 2).alias("total_revenue"),
            spark_round(avg("fare_amount"), 2).alias("avg_fare"),
            spark_round(avg("trip_distance"), 2).alias("avg_distance"),
        )
        .filter(col("trips") >= 10)
        .withColumn("year_month", lit(year_month))
        .select(
            "year_month", "pu_borough", "pu_zone", "do_borough", "do_zone",
            "trips", "total_revenue", "avg_fare", "avg_distance",
        )
    )

    agg_payment = (
        enriched.groupBy(coalesce(col("payment_type"), lit(0)).cast("int").alias("payment_type"), "is_congestion_trip")
        .agg(
            count("*").alias("trips"),
            spark_round(avg("fare_amount"), 2).alias("avg_fare"),
            spark_round(avg("tip_amount"), 2).alias("avg_tip"),
            spark_round(avg("tip_pct"), 2).alias("avg_tip_pct"),
            spark_round(spark_sum("congestion_fee"), 2).alias("total_congestion_fee"),
        )
        .withColumn("year_month", lit(year_month))
        .select(
            "year_month", "payment_type", "is_congestion_trip",
            "trips", "avg_fare", "avg_tip", "avg_tip_pct", "total_congestion_fee",
        )
    )

    agg_daily.coalesce(1).write.mode("overwrite").option("header", "true").csv(os.path.join(out_dir, "daily_demand"))
    agg_routes.coalesce(1).write.mode("overwrite").option("header", "true").csv(os.path.join(out_dir, "zone_routes"))
    agg_payment.coalesce(1).write.mode("overwrite").option("header", "true").csv(os.path.join(out_dir, "payment_tipping"))

    summary = {
        "year_month": year_month,
        "raw_rows": raw_rows,
        "dedup_rows": dedup_rows,
        "clean_rows": clean_rows,
    }
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("SPARK_SUMMARY:", json.dumps(summary))
    spark.stop()


if __name__ == "__main__":
    main()
