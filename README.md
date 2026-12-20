\# NYC Yellow Taxi Mobility Analytics Pipeline \& Dashboard



An end-to-end data engineering and business intelligence platform built to ingest, clean, transform, and serve \*\*79.85M+ NYC TLC Yellow Taxi trip records\*\*. The system pairs a containerized \*\*Apache Airflow + PySpark + Docker + PostgreSQL\*\* pipeline with a 4-page, dark-themed \*\*Power BI\*\* analytical dashboard (`nyc\_tlc\_dashboard.pbix`).



\---



\## Project Overview



\- \*\*Trips Processed:\*\* `79.85M`

\- \*\*Total Revenue Tracked:\*\* `$2.37B`

\- \*\*Average Fare:\*\* `$34.13`

\- \*\*CBD Congestion Fees Tracked:\*\* `$43.84M`

\- \*\*Time Coverage:\*\* `2025-01-01` onward (auto-expanding as new monthly partitions load)



\---



\## Repository Structure



nyc-tlc-pipeline/

â”œâ”€â”€ airflow/                 # Airflow DAGs \& orchestration config

â”œâ”€â”€ dashboard\_backgrounds/   # Custom dark-mode SVG backgrounds for Power BI

â”œâ”€â”€ data/                    # Local raw/staged NYC TLC trip data

â”œâ”€â”€ postgres/                # PostgreSQL init/config files

â”œâ”€â”€ scripts/                 # PySpark transformation \& processing scripts

â”œâ”€â”€ sql/                     # Warehouse schema, tables \& analytical views

â”œâ”€â”€ themes/                  # Custom Power BI dark theme JSON

â”œâ”€â”€ docker-compose.yml       # Containerized stack definition

â”œâ”€â”€ nyc\_tlc\_dashboard.pbix   # 4-page interactive Power BI report

â””â”€â”€ README.md



\---



\## Business Questions Answered



\### 1. Demand \& Peak Hours

\- \*\*When does NYC Yellow Taxi demand peak across a 24-hour cycle, and how does that rhythm differ by borough?\*\*

&#x20; - Answered via `public.agg\_daily\_demand` and `public.vw\_peak\_demand\_by\_borough`, tracking hourly pickup distribution and ranking peak hours (`18:00â€“20:00` evening peaks in Manhattan).

\- \*\*How do daily trip volumes and total revenue trend over time from 2025 onward?\*\*

&#x20; - Tracked on the dual-axis combo chart (`Sum of trips` vs. `Sum of total\_revenue`) using an open-ended `2025-01-01+` timeline that extends forward automatically with each ETL load.

\- \*\*Which boroughs and hours account for the highest share of monthly pickup volume and revenue?\*\*

&#x20; - Surfaced in the ranked \*Peak Hour by Borough\* table alongside `peak\_hour\_share` and `year\_month`.



\### 2. Borough Heatmap

\- \*\*Where and when is pickup demand most concentrated across NYC boroughs?\*\*

&#x20; - Visualizes borough-by-time demand intensity to pinpoint high-utilization windows versus low-demand hours.



\### 3. Top Corridors

\- \*\*Which origin-destination (`pu\_zone` -> `do\_zone`) routes drive the highest trip volume and revenue?\*\*

&#x20; - Answered via `public.agg\_zone\_routes` and `public.vw\_top\_zone\_routes`, ranked by revenue and trip volume with route-level tooltips.



\### 4. Tolls, Congestion Pricing \& Tipping Behavior

\- \*\*What is the volume, fare, and revenue impact of Central Business District (CBD) congestion pricing (`is\_congestion\_trip`)?\*\*

&#x20; - Answered via `public.vw\_congestion\_pricing\_impact`, comparing congestion vs. non-congestion trip counts, average fares, and total surcharge revenue (`$43.84M`).

\- \*\*How do riders pay for Yellow Taxi trips, and how do average fares vary by payment method?\*\*

&#x20; - Tracked in `public.vw\_payment\_economics` across all 6 payment methods (`Credit Card`, `Flex Fare / Unspecified`, `Cash`, `Dispute`, `No Charge`, `Unknown`).

\- \*\*Why do cash tips appear as `0.00%`, and what is the true tipping benchmark?\*\*

&#x20; - Audited via `tip\_recorded\_on\_meter`, isolating electronic Credit Card trips (\*\*53.47M trips\*\*, \*\*24.84% average tip\*\*) from Cash trips (\*\*7.41M trips\*\*, unrecorded on taxi fare meters).



\---



\## End-to-End Architecture



Raw NYC TLC Yellow Taxi Trip Data (Monthly Parquet / CSV Files)

&#x20;       â”‚

&#x20;       â–¼

\[ Apache Airflow (Docker) ]

&#x20; - Schedules \& orchestrates ingestion, Spark jobs, and SQL checks

&#x20; - Tracks processed partitions in public.etl\_loaded\_months

&#x20; - Ensures idempotent, re-runnable incremental monthly loads

&#x20;       â”‚

&#x20;       â–¼

\[ Apache Spark / PySpark (Docker) ]

&#x20; - Distributed cleaning, type casting \& timestamp standardization

&#x20; - Dimension enrichment (dim\_zone, dim\_payment\_type)

&#x20; - CBD congestion pricing flagging (is\_congestion\_trip)

&#x20; - Meter tip audit flags (tip\_recorded\_on\_meter)

&#x20; - Pre-aggregations into BI-ready fact grains

&#x20;       â”‚

&#x20;       â–¼

\[ PostgreSQL (public schema warehouse) ]

&#x20; - Metadata \& Dimension tables (etl\_loaded\_months, dim\_\*)

&#x20; - Aggregated Fact tables (agg\_daily\_demand, agg\_zone\_routes, etc.)

&#x20; - Analytical SQL views (vw\_peak\_demand\_by\_borough, vw\_payment\_\*, etc.)

&#x20;       â”‚

&#x20;       â–¼

\[ Power BI Desktop (4-Page Report) ]

&#x20; - Demand \& Peak Hours  |  Borough Heatmap

&#x20; - Top Corridors        |  Tolls \& Tips

&#x20; - Custom dark-mode SVG frames with transparent visual overlays



\---



\## Data Pipeline \& Serving Layer



\### Orchestration \& Processing

\- \*\*Apache Airflow:\*\* Runs inside Docker Compose alongside PostgreSQL and PySpark. Checks `public.etl\_loaded\_months` to process only new monthly partitions, triggers Spark transformations, writes idempotent outputs to PostgreSQL, and verifies loaded totals.

\- \*\*PySpark:\*\* Cleans raw records, standardizes timestamps (`pickup\_date`, `pickup\_hour`, `year\_month`), joins lookup dimensions (`dim\_zone`, `dim\_payment\_type`), flags CBD congestion trips (`is\_congestion\_trip`), flags meter-recorded tips (`tip\_recorded\_on\_meter`), and pre-aggregates data for responsive BI queries across \~79.85M trips.



\### Base Tables (`public` schema)

| Object Name | Role | Description |

| :--- | :--- | :--- |

| `public.etl\_loaded\_months` | Metadata | Tracks loaded monthly partitions for incremental ETL execution |

| `public.dim\_payment\_type` | Dimension | Maps numeric `payment\_type` codes to readable `payment\_label` values |

| `public.dim\_zone` | Dimension | NYC Taxi Zone lookup mapping Location IDs to boroughs and zone names |

| `public.agg\_daily\_demand` | Fact / Agg | Daily and hourly pickup volume (`trips`), `total\_revenue`, and borough demand |

| `public.agg\_zone\_routes` | Fact / Agg | Origin-destination route aggregations (`pu\_zone`, `do\_zone`, `trips`, `total\_revenue`) |

| `public.agg\_payment\_tipping` | Fact / Agg | Aggregated trip counts, fares, congestion fees, and tipping metrics by payment type |



\### Analytical Views (`public` schema)

| View Name | Purpose | Key Columns |

| :--- | :--- | :--- |

| `public.vw\_peak\_demand\_by\_borough` | Ranks peak pickup hours and revenue share per borough and month | `borough`, `peak\_hour`, `trips`, `revenue`, `peak\_hour\_share`, `year\_month` |

| `public.vw\_top\_zone\_routes` | Ranks highest-volume and highest-revenue pickup-to-dropoff corridors | `pu\_borough`, `pu\_zone`, `do\_borough`, `do\_zone`, `trips`, `total\_revenue`, `year\_month` |

| `public.vw\_congestion\_pricing\_impact` | Compares congestion vs. non-congestion trips, fares, and surcharge revenue | `is\_congestion\_trip`, `total\_trips`, `avg\_fare`, `avg\_tip`, `avg\_tip\_pct`, `total\_congestion\_fee`, `year\_month` |

| `public.vw\_payment\_economics` | Audits payment method distribution, average fares, and tipping behavior | `payment\_label`, `trips`, `avg\_fare`, `avg\_tip\_pct`, `tip\_recorded\_on\_meter`, `is\_congestion\_trip`, `year\_month` |



\---



\## Tech Stack



\- \*\*Orchestration:\*\* Apache Airflow

\- \*\*Processing Engine:\*\* Apache Spark (PySpark)

\- \*\*Containerization:\*\* Docker \& Docker Compose

\- \*\*Database / Serving:\*\* PostgreSQL (`public` schema)

\- \*\*BI \& Visualization:\*\* Power BI Desktop (`nyc\_tlc\_dashboard.pbix`)

\- \*\*Design System:\*\* Dark surface `#18181C`, Taxi Yellow `#F7B801`, Sky Cyan `#38BDF8`, Slate Gray `#4B5563`



\---



\## Power BI Dashboard Pages



1\. \*\*Demand \& Peak Hours:\*\* KPI strip (`79.85M` trips, `$2.37bn` revenue, `$34.13` avg fare, `$43.84M` congestion fees), `Month` dropdown filter, 24-hour borough demand line chart, ranked \*Peak Hour by Borough\* table, and \*Daily Revenue \& Trip Volume\* combo chart (`2025-01-01+`).

2\. \*\*Borough Heatmap:\*\* Borough-by-time demand intensity with interactive cross-filtering.

3\. \*\*Top Corridors:\*\* Highest-volume and highest-revenue `pu\_zone` -> `do\_zone` routes with hover tooltips.

4\. \*\*Tolls \& Tips:\*\* `year\_month` and `is\_congestion\_trip` slicers, meter data note, \*Congestion vs. Non-Congestion Trips\* combo chart, compact payment summary table, and \*Average Tip % by Payment Method\* horizontal bar chart.



\---



\## Key Analytical Findings



\- \*\*Credit Card Dominance:\*\* Credit card trips account for \*\*53.47M\*\* of the \*\*79.85M\*\* total trips (\~67%), averaging a \*\*$20.32 fare\*\* and \*\*24.84% tip\*\*.

\- \*\*Cash Tipping Blind Spot:\*\* Cash trips (\*\*7.41M\*\*) appear as \*\*0.00% tip\*\* because NYC taxi fare meters do not record cash gratuities.

\- \*\*Congestion Pricing Footprint:\*\* Congestion-zone trips (`is\_congestion\_trip = True`) generate \*\*$43.84M\*\* in congestion fees and represent the majority of recorded trip volume.

\- \*\*Evening Peak Concentration:\*\* Manhattan dominates peak-hour pickup volume, peaking strongly during evening commute hours (\*\*18:00â€“20:00\*\*).



## Data Source & Dynamic Ingestion

Raw NYC TLC Yellow Taxi trip files (`yellow_tripdata_YYYY-MM.parquet`, ~65â€“75 MB per month) are **not stored in this repository**.

- **Source:** [NYC Taxi & Limousine Commission (TLC) Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)
- **Why excluded from Git:** The pipeline dynamically fetches and processes new monthly partitions as they are released, tracking already-loaded months in `public.etl_loaded_months` so raw Parquet files are not pushed to repo
