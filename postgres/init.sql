CREATE DATABASE nyc_tlc_db;

\c nyc_tlc_db;

CREATE TABLE IF NOT EXISTS etl_loaded_months (
    year_month VARCHAR(7) PRIMARY KEY,
    raw_rows BIGINT NOT NULL,
    clean_rows BIGINT NOT NULL,
    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS agg_daily_demand (
    year_month VARCHAR(7) NOT NULL,
    pickup_date DATE NOT NULL,
    pickup_hour INT NOT NULL,
    borough VARCHAR(50) NOT NULL,
    trips BIGINT NOT NULL,
    total_revenue NUMERIC(14, 2) NOT NULL,
    avg_fare NUMERIC(10, 2) NOT NULL,
    avg_distance NUMERIC(10, 2) NOT NULL,
    avg_duration_min NUMERIC(10, 2) NOT NULL,
    total_congestion_fee NUMERIC(14, 2) NOT NULL,
    PRIMARY KEY (year_month, pickup_date, pickup_hour, borough)
);

CREATE TABLE IF NOT EXISTS agg_zone_routes (
    year_month VARCHAR(7) NOT NULL,
    pu_borough VARCHAR(50) NOT NULL,
    pu_zone VARCHAR(100) NOT NULL,
    do_borough VARCHAR(50) NOT NULL,
    do_zone VARCHAR(100) NOT NULL,
    trips BIGINT NOT NULL,
    total_revenue NUMERIC(14, 2) NOT NULL,
    avg_fare NUMERIC(10, 2) NOT NULL,
    avg_distance NUMERIC(10, 2) NOT NULL,
    PRIMARY KEY (year_month, pu_borough, pu_zone, do_borough, do_zone)
);

CREATE TABLE IF NOT EXISTS agg_payment_tipping (
    year_month VARCHAR(7) NOT NULL,
    payment_type INT NOT NULL,
    is_congestion_trip BOOLEAN NOT NULL,
    trips BIGINT NOT NULL,
    avg_fare NUMERIC(10, 2) NOT NULL,
    avg_tip NUMERIC(10, 2) NOT NULL,
    avg_tip_pct NUMERIC(10, 2) NOT NULL,
    total_congestion_fee NUMERIC(14, 2) NOT NULL,
    PRIMARY KEY (year_month, payment_type, is_congestion_trip)
);
