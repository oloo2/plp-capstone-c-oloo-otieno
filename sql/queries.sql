-- ============================================================================
-- Kenya County Primary & Maternal Health Service Readiness & Immunization Equity
-- Complete Analytical SQL Suite (Queries 1 to 6) for SQLite (kenya_health.db)
-- ============================================================================

-- Query 1: National & Setting-Type Service Readiness Scorecard (Multi-Table JOIN)
-- Purpose: Compare primary care coverage and medicine reliability across Urban,
-- Peri-Urban, Rural, and ASAL county classifications against MoH benchmarks.
SELECT
    c.setting_type,
    COUNT(DISTINCT c.county_code) AS county_count,
    COUNT(h.record_id) AS cluster_quarters,
    SUM(h.opd_visits) AS total_opd_visits,
    ROUND(AVG(h.anc4_coverage_pct), 2) AS avg_anc4_pct,
    ROUND(AVG(h.skilled_birth_att_pct), 2) AS avg_sba_pct,
    ROUND(AVG(h.full_immunization_pct), 2) AS avg_immunization_pct,
    ROUND(AVG(h.essential_med_stockout_days), 2) AS avg_stockout_days,
    ROUND(AVG(h.tracer_commodity_avail_pct), 2) AS avg_commodity_avail_pct
FROM health_indicators h
JOIN counties c
    ON h.county_code = c.county_code
GROUP BY c.setting_type
ORDER BY avg_immunization_pct DESC;


-- Query 2: Tier-1 Priority Deficit Counties (JOIN + GROUP BY ... HAVING)
-- Purpose: Isolate counties simultaneously missing the >= 80% Full Immunization
-- benchmark AND suffering severe medicine stockouts (>= 12.0 days/quarter).
SELECT
    c.county_code,
    c.county_name,
    c.region,
    c.setting_type,
    c.chp_per_10k_pop,
    ROUND(AVG(h.full_immunization_pct), 2) AS avg_immunization_pct,
    ROUND(AVG(h.skilled_birth_att_pct), 2) AS avg_sba_pct,
    ROUND(AVG(h.essential_med_stockout_days), 2) AS avg_stockout_days,
    ROUND(AVG(h.tracer_commodity_avail_pct), 2) AS avg_commodity_avail_pct
FROM health_indicators h
JOIN counties c
    ON h.county_code = c.county_code
GROUP BY
    c.county_code,
    c.county_name,
    c.region,
    c.setting_type,
    c.chp_per_10k_pop
HAVING AVG(h.full_immunization_pct) < 80.0
   AND AVG(h.essential_med_stockout_days) >= 12.0
ORDER BY avg_immunization_pct ASC, avg_stockout_days DESC;


-- Query 3: Quarterly Immunization Trajectory & QoQ Delta (CTE + LAG Window Function)
-- Purpose: Track quarterly immunization recovery from 2024-Q1 to 2026-Q4 across
-- ASAL vs. Non-ASAL settings using a Common Table Expression and LAG().
WITH quarterly_setting AS (
    SELECT
        CASE WHEN c.setting_type = 'ASAL' THEN 'ASAL' ELSE 'Non-ASAL' END AS equity_group,
        h.quarter,
        MIN(h.report_date) AS quarter_start,
        ROUND(AVG(h.full_immunization_pct), 2) AS avg_fic_pct,
        ROUND(AVG(h.essential_med_stockout_days), 2) AS avg_stockout_days
    FROM health_indicators h
    JOIN counties c
        ON h.county_code = c.county_code
    GROUP BY equity_group, h.quarter
)
SELECT
    equity_group,
    quarter,
    avg_fic_pct,
    LAG(avg_fic_pct) OVER (PARTITION BY equity_group ORDER BY quarter_start) AS prev_quarter_fic_pct,
    ROUND(
        avg_fic_pct - LAG(avg_fic_pct) OVER (PARTITION BY equity_group ORDER BY quarter_start),
        2
    ) AS qoq_fic_change_pp,
    avg_stockout_days
FROM quarterly_setting
ORDER BY equity_group, quarter_start;


-- Query 4: Regional Composite Readiness Ranking (CTE + RANK Window Function)
-- Purpose: Rank all 8 Kenyan regions on a composite Readiness Index combining
-- Full Immunization Coverage and Tracer Commodity Availability.
WITH regional_metrics AS (
    SELECT
        c.region,
        COUNT(DISTINCT c.county_code) AS counties,
        SUM(h.opd_visits) AS total_opd_visits,
        ROUND(AVG(h.full_immunization_pct), 2) AS avg_immunization_pct,
        ROUND(AVG(h.tracer_commodity_avail_pct), 2) AS avg_commodity_avail_pct,
        ROUND((AVG(h.full_immunization_pct) + AVG(h.tracer_commodity_avail_pct)) / 2.0, 2) AS readiness_index
    FROM health_indicators h
    JOIN counties c
        ON h.county_code = c.county_code
    GROUP BY c.region
)
SELECT
    RANK() OVER (ORDER BY readiness_index DESC) AS readiness_rank,
    region,
    counties,
    total_opd_visits,
    avg_immunization_pct,
    avg_commodity_avail_pct,
    readiness_index
FROM regional_metrics
ORDER BY readiness_rank ASC;


-- Query 5: KEPH Facility Tier Performance Gap (Dispensaries vs. Sub-County Hospitals)
-- Purpose: Quantify last-mile supply chain and service delivery gaps across
-- KEPH Level 2 (Dispensary), Level 3 (Health Centre), and Level 4 (Hospital).
SELECT
    h.keph_level,
    c.setting_type,
    COUNT(h.record_id) AS facility_clusters,
    ROUND(AVG(h.opd_visits), 0) AS mean_quarterly_opd,
    ROUND(AVG(h.anc4_coverage_pct), 2) AS avg_anc4_pct,
    ROUND(AVG(h.skilled_birth_att_pct), 2) AS avg_sba_pct,
    ROUND(AVG(h.full_immunization_pct), 2) AS avg_immunization_pct,
    ROUND(AVG(h.essential_med_stockout_days), 2) AS avg_stockout_days
FROM health_indicators h
JOIN counties c
    ON h.county_code = c.county_code
GROUP BY h.keph_level, c.setting_type
ORDER BY h.keph_level ASC, avg_immunization_pct DESC;


-- Query 6: Community Health Promoter (CHP) Workforce Density Multiplier
-- Purpose: Evaluate how CHP staffing density (< 9.0, 9.0-11.9, >= 12.0 per 10k pop)
-- impacts maternal care continuity (ANC 4+ to Skilled Birth Attendance) and immunization.
SELECT
    CASE
        WHEN c.chp_per_10k_pop >= 12.0 THEN 'High CHP Density (>= 12 / 10k)'
        WHEN c.chp_per_10k_pop >= 9.0 THEN 'Moderate CHP Density (9.0 - 11.9 / 10k)'
        ELSE 'Low CHP Density (< 9.0 / 10k)'
    END AS chp_density_tier,
    COUNT(DISTINCT c.county_code) AS county_count,
    ROUND(AVG(c.chp_per_10k_pop), 2) AS mean_chp_per_10k,
    ROUND(AVG(h.anc4_coverage_pct), 2) AS avg_anc4_pct,
    ROUND(AVG(h.skilled_birth_att_pct), 2) AS avg_sba_pct,
    ROUND(AVG(h.full_immunization_pct), 2) AS avg_immunization_pct,
    ROUND(AVG(c.sha_coverage_pct), 2) AS avg_sha_coverage_pct
FROM health_indicators h
JOIN counties c
    ON h.county_code = c.county_code
GROUP BY chp_density_tier
ORDER BY avg_immunization_pct DESC;
