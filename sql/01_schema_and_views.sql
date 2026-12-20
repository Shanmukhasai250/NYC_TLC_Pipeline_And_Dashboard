\c nyc_tlc_db;

CREATE TABLE IF NOT EXISTS dim_zone (
    location_id INT PRIMARY KEY,
    borough VARCHAR(50) NOT NULL,
    zone_name VARCHAR(120) NOT NULL,
    service_zone VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS dim_payment_type (
    payment_type INT PRIMARY KEY,
    payment_label VARCHAR(40) NOT NULL,
    tip_recorded_on_meter BOOLEAN NOT NULL
);

INSERT INTO dim_payment_type (payment_type, payment_label, tip_recorded_on_meter)
VALUES
    (0, 'Flex Fare / Unspecified', FALSE),
    (1, 'Credit Card', TRUE),
    (2, 'Cash', FALSE),
    (3, 'No Charge', FALSE),
    (4, 'Dispute', FALSE),
    (5, 'Unknown', FALSE),
    (6, 'Voided Trip', FALSE)
ON CONFLICT (payment_type) DO UPDATE SET
    payment_label = EXCLUDED.payment_label,
    tip_recorded_on_meter = EXCLUDED.tip_recorded_on_meter;

CREATE INDEX IF NOT EXISTS idx_daily_demand_ym_date ON agg_daily_demand (year_month, pickup_date);
CREATE INDEX IF NOT EXISTS idx_zone_routes_ym_rev ON agg_zone_routes (year_month, total_revenue DESC);

CREATE OR REPLACE VIEW vw_top_zone_routes AS
SELECT
    year_month,
    pu_borough,
    pu_zone,
    do_borough,
    do_zone,
    trips,
    total_revenue,
    avg_fare,
    avg_distance,
    ROUND((total_revenue / NULLIF(trips, 0))::numeric, 2) AS revenue_per_trip,
    DENSE_RANK() OVER (PARTITION BY year_month ORDER BY total_revenue DESC) AS revenue_rank
FROM agg_zone_routes;

CREATE OR REPLACE VIEW vw_payment_economics AS
SELECT
    p.year_month,
    p.payment_type,
    COALESCE(d.payment_label, 'Other') AS payment_label,
    COALESCE(d.tip_recorded_on_meter, FALSE) AS tip_recorded_on_meter,
    p.is_congestion_trip,
    p.trips,
    p.avg_fare,
    p.avg_tip,
    p.avg_tip_pct,
    p.total_congestion_fee
FROM agg_payment_tipping p
LEFT JOIN dim_payment_type d ON p.payment_type = d.payment_type;
