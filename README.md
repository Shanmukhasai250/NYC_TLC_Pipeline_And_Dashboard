# NYC Yellow Taxi Mobility Analytics Pipeline & Dashboard

An end-to-end data engineering and business intelligence platform built to ingest, clean, transform, and serve **79.85M+ NYC TLC Yellow Taxi trip records**. The system pairs a containerized **Apache Airflow + PySpark + Docker + PostgreSQL** pipeline with a 4-page, dark-themed **Power BI** analytical dashboard (`nyc_tlc_dashboard.pbix`).

---

## Project Overview

- **Trips Processed:** `79.85M`
- **Total Revenue Tracked:** `$2.37B`
- **Average Fare:** `$34.13`
- **CBD Congestion Fees Tracked:** `$43.84M`
- **Time Coverage:** `2025-01-01` onward (auto-expanding as new monthly partitions load)

---

## Data Source & Dynamic Ingestion

Raw NYC TLC Yellow Taxi trip files (`yellow_tripdata_YYYY-MM.parquet`, ~65–75 MB per month) are **not stored in this repository**.

- **Source:** [NYC Taxi & Limousine Commission (TLC) Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)
- **Why excluded from Git:** The pipeline dynamically fetches and processes new monthly partitions as they are released, tracking already-loaded months in `public.etl_loaded_months` so raw Parquet files never need to be committed or pushed to GitHub.

---

## Repository Structure

```text
nyc-tlc-pipeline/
├── airflow/                  # Airflow DAGs & orchestration config
├── dashboard_backgrounds/    # Custom dark-mode SVG backgrounds for Power BI
├── data/                     # Local raw/staged NYC TLC trip data (gitignored)
├── postgres/                 # PostgreSQL init/config files
├── scripts/                  # PySpark transformation & processing scripts
├── sql/                      # Warehouse schema, tables & analytical views
├── themes/                   # Custom Power BI dark theme JSON
├── docker-compose.yml         # Containerized stack definition
├── nyc_tlc_dashboard.pbix     # 4-page interactive Power BI report
└── README.md
```

## Business Questions Answered

### 1. Demand & Peak Hours

- **When does NYC Yellow Taxi demand peak across a 24-hour cycle, and how does that rhythm differ by borough?**
  - Answered via `public.agg_daily_demand` and `public.vw_peak_demand_by_borough`, tracking hourly pickup distribution and ranking peak hours (`18:00-20:00` evening peaks in Manhattan).

- **How do daily trip volumes and total revenue trend over time from 2025 onward?**
  - Tracked on the dual-axis combo chart (`Sum of trips` vs. `Sum of total_revenue`) using an open-ended `2025-01-01+` timeline that extends forward automatically with each ETL load.

- **Which boroughs and hours account for the highest share of monthly pickup volume and revenue?**
  - Surfaced in the ranked *Peak Hour by Borough* table alongside `peak_hour_share` and `year_month`.

### 2. Borough Heatmap

- **Where and when is pickup demand most concentrated across NYC boroughs?**
  - Visualizes borough-by-time demand intensity to pinpoint high-utilization windows versus low-demand hours.

### 3. Top Corridors

- **Which origin-destination (`pu_zone` -> `do_zone`) routes drive the highest trip volume and revenue?**
  - Answered via `public.agg_zone_routes` and `public.vw_top_zone_routes`, ranked by revenue and trip volume with route-level tooltips.

### 4. Tolls, Congestion Pricing & Tipping Behavior

- **What is the volume, fare, and revenue impact of Central Business District (CBD) congestion pricing (`is_congestion_trip`)?**
  - Answered via `public.vw_congestion_pricing_impact`, comparing congestion vs. non-congestion trip counts, average fares, and total surcharge revenue (`$43.84M`).

- **How do riders pay for Yellow Taxi trips, and how do average fares vary by payment method?**
  - Tracked in `public.vw_payment_economics` across all 6 payment methods (`Credit Card`, `Flex Fare / Unspecified`, `Cash`, `Dispute`, `No Charge`, `Unknown`).

- **Why do cash tips appear as `0.00%`, and what is the true tipping benchmark?**
  - Audited via `tip_recorded_on_meter`, isolating electronic Credit Card trips (**53.47M trips**, **24.84% average tip**) from Cash trips (**7.41M trips**, unrecorded on taxi fare meters).

---

## End-to-End Architecture

```text
Raw NYC TLC Yellow Taxi Trip Data (Monthly Parquet / CSV Files)
        |
        v
[ Apache Airflow (Docker) ]
  - Schedules & orchestrates ingestion, Spark jobs, and SQL checks
  - Tracks processed partitions in public.etl_loaded_months
  - Ensures idempotent, re-runnable incremental monthly loads
        |
        v
[ Apache Spark / PySpark (Docker) ]
  - Distributed cleaning, type casting & timestamp standardization
  - Dimension enrichment (dim_zone, dim_payment_type)
  - CBD congestion pricing flagging (is_congestion_trip)
  - Meter tip audit flags (tip_recorded_on_meter)
  - Pre-aggregations into BI-ready fact grains
        |
        v
[ PostgreSQL (public schema warehouse) ]
  - Metadata & Dimension tables (etl_loaded_months, dim_*)
  - Aggregated Fact tables (agg_daily_demand, agg_zone_routes, etc.)
  - Analytical SQL views (vw_peak_demand_by_borough, vw_payment_*, etc.)
        |
        v
[ Power BI Desktop (4-Page Report) ]
  - Demand & Peak Hours  |  Borough Heatmap
  - Top Corridors        |  Tolls & Tips
  - Custom dark-mode SVG frames with transparent visual overlays
```

---

## How the Pipeline Works (Step-by-Step)

### 1. Incremental Month Detection (`scripts/01_check_and_download.py`)

- Queries `public.etl_loaded_months` in PostgreSQL to check which monthly partitions are already processed.
- Downloads only new `yellow_tripdata_YYYY-MM.parquet` files from the NYC TLC portal into `data/` (which stays gitignored).

### 2. Distributed Transformation (`scripts/02_spark_transform.py`)

- Uses PySpark inside Docker to clean raw Parquet records, standardize timestamps (`pickup_date`, `pickup_hour`, `year_month`), and enforce numeric types.
- Joins NYC Taxi Zone (`dim_zone`) and payment lookup (`dim_payment_type`) tables to enrich pickup/dropoff boroughs, zones, and readable payment labels.
- Adds domain flags: `is_congestion_trip` (CBD congestion surcharge tracking) and `tip_recorded_on_meter` (separating electronic Credit Card tips from unrecorded Cash tips).
- Pre-aggregates ~79.85M raw trips into daily demand, zone-to-zone route, and payment/tipping grains so Power BI stays fast.

### 3. Warehouse Load & Validation (`scripts/03_load_postgres.py` + `sql/01_schema_and_views.sql`)

- Loads aggregated outputs into PostgreSQL (`public` schema) tables (`agg_daily_demand`, `agg_zone_routes`, `agg_payment_tipping`) with idempotent handling to avoid duplicates on re-runs.
- Registers each completed partition in `public.etl_loaded_months` and exposes BI-ready SQL views (`vw_peak_demand_by_borough`, `vw_top_zone_routes`, `vw_congestion_pricing_impact`, `vw_payment_economics`).

### 4. Orchestration (`airflow/dags/nyc_tlc_dag.py`)

- Runs inside Docker Compose to automate the full sequence: check/download -> PySpark transform -> PostgreSQL load -> post-load verification.

### 5. BI & Visual Design (`nyc_tlc_dashboard.pbix`)

- Connects Power BI directly to the PostgreSQL analytical views.
- Uses custom dark-mode SVG backgrounds (`dashboard_backgrounds/`) and a matching JSON theme (`themes/`) with transparent visual overlays.

---

## Tech Stack

- **Orchestration:** Apache Airflow
- **Processing Engine:** Apache Spark (PySpark)
- **Containerization:** Docker & Docker Compose
- **Database / Serving:** PostgreSQL (`public` schema)
- **BI & Visualization:** Power BI Desktop (`nyc_tlc_dashboard.pbix`)
- **Design System:** Dark surface `#18181C`, Taxi Yellow `#F7B801`, Sky Cyan `#38BDF8`, Slate Gray `#4B5563`

---

## Power BI Dashboard Pages

### 1. Demand & Peak Hours

- KPI strip (`79.85M` trips, `$2.37bn` revenue, `$34.13` avg fare, `$43.84M` congestion fees).
- `Month` dropdown filter.
- 24-hour borough demand line chart.
- Ranked *Peak Hour by Borough* table.
- *Daily Revenue & Trip Volume* combo chart (`2025-01-01+`).

### 2. Borough Heatmap

- Borough-by-time demand intensity with interactive cross-filtering.

### 3. Top Corridors

- Highest-volume and highest-revenue `pu_zone` -> `do_zone` routes with hover tooltips.

### 4. Tolls & Tips

- `year_month` and `is_congestion_trip` slicers.
- Meter data note.
- *Congestion vs. Non-Congestion Trips* combo chart.
- Compact payment summary table.
- *Average Tip % by Payment Method* horizontal bar chart.

---

## Key Analytical Findings

- **Credit Card Dominance:** Credit card trips account for **53.47M** of the **79.85M** total trips (~67%), averaging a **$20.32 fare** and **24.84% tip**.

- **Cash Tipping Blind Spot:** Cash trips (**7.41M**) appear as **0.00% tip** because NYC taxi fare meters do not record cash gratuities.

- **Congestion Pricing Footprint:** Congestion-zone trips (`is_congestion_trip = True`) generate **$43.84M** in congestion fees and represent the majority of recorded trip volume.

- **Evening Peak Concentration:** Manhattan dominates peak-hour pickup volume, peaking strongly during evening commute hours (**18:00-20:00**).

---

