-- ============================================================================
-- Kenya County Primary & Maternal Health Service Readiness & Equity (Track C)
-- File: sql/queries.sql
-- Database: kenya_health.db (Tables: counties, health_indicators)
-- ============================================================================

-- Q1 (JOIN & Regional Aggregation):
-- Question: How do maternal & child health coverage rates (ANC4, Skilled Birth
-- Attendance, Full Immunization) and essential medicine stockout days compare
-- across Kenya's 8 geographic regions and setting types (Urban, Peri-Urban, Rural, ASAL)?
SELECT
    c.region,
    c.setting_type,
    COUNT(DISTINCT c.county_code) AS county_count,
    COUNT(h.record_id) AS reporting_clusters,
    ROUND(AVG(h.anc4_coverage_pct), 2) AS avg_anc4_pct,
    ROUND(AVG(h.skilled_birth_att_pct), 2) AS avg_sba_pct,
    ROUND(AVG(h.full_immunization_pct), 2) AS avg_immunization_pct,
    ROUND(AVG(h.essential_med_stockout_days), 2) AS avg_stockout_days,
    ROUND(AVG(h.tracer_commodity_avail_pct), 2) AS avg_commodity_avail_pct
FROM health_indicators h
JOIN counties c ON h.county_code = c.county_code
GROUP BY c.region, c.setting_type
ORDER BY avg_immunization_pct DESC;


-- Q2 (JOIN + GROUP BY with HAVING — High-Priority Deficit Counties):
-- Question: Which counties fall below Kenya's 80% Full Immunization target AND
-- experience severe medicine stockouts (average >= 12 stockout days/quarter)?
SELECT
    c.county_code,
    c.county_name,
    c.region,
    c.setting_type,
    c.chp_per_10k_pop,
    c.sha_coverage_pct,
    ROUND(AVG(h.full_immunization_pct), 2) AS avg_immunization_pct,
    ROUND(AVG(h.skilled_birth_att_pct), 2) AS avg_sba_pct,
    ROUND(AVG(h.essential_med_stockout_days), 2) AS avg_stockout_days
FROM health_indicators h
JOIN counties c ON h.county_code = c.county_code
GROUP BY c.county_code, c.county_name, c.region, c.setting_type, c.chp_per_10k_pop, c.sha_coverage_pct
HAVING AVG(h.full_immunization_pct) < 80.0
   AND AVG(h.essential_med_stockout_days) >= 12.0
ORDER BY avg_immunization_pct ASC, avg_stockout_days DESC;


-- Q3 (JOIN & KEPH Facility Tier Performance):
-- Question: How does service delivery readiness (OPD volume, SBA, immunization,
-- and commodity availability) differ across KEPH Level 2, Level 3, and Level 4 facilities?
SELECT
    h.keph_level,
    COUNT(h.record_id) AS cluster_quarters,
    SUM(h.opd_visits) AS total_opd_visits,
    ROUND(AVG(h.opd_visits), 0) AS avg_quarterly_opd,
    ROUND(AVG(h.anc4_coverage_pct), 2) AS avg_anc4_pct,
    ROUND(AVG(h.skilled_birth_att_pct), 2) AS avg_sba_pct,
    ROUND(AVG(h.full_immunization_pct), 2) AS avg_immunization_pct,
    ROUND(AVG(h.tracer_commodity_avail_pct), 2) AS avg_commodity_avail_pct
FROM health_indicators h
JOIN counties c ON h.county_code = c.county_code
GROUP BY h.keph_level
ORDER BY avg_immunization_pct DESC;


-- Q4 (CTE + Window Function LAG — Multi-Year Quarterly Trajectory 2024–2026):
-- Question: What is the national quarterly trend in immunization coverage, skilled
-- birth attendance, and stockout days from 2024-Q1 to 2026-Q4, and what is the
-- quarter-over-quarter (QoQ) change?
WITH quarterly_kpis AS (
    SELECT
        SUBSTR(report_date, 1, 7) AS report_quarter_start,
        SUM(opd_visits) AS total_opd_visits,
        ROUND(AVG(full_immunization_pct), 2) AS avg_imm_pct,
        ROUND(AVG(skilled_birth_att_pct), 2) AS avg_sba_pct,
        ROUND(AVG(essential_med_stockout_days), 2) AS avg_stockout_days
    FROM health_indicators
    GROUP BY SUBSTR(report_date, 1, 7)
)
SELECT
    report_quarter_start,
    total_opd_visits,
    avg_imm_pct,
    ROUND(avg_imm_pct - LAG(avg_imm_pct) OVER (ORDER BY report_quarter_start), 2) AS qoq_imm_change_pp,
    avg_sba_pct,
    avg_stockout_days,
    ROUND(avg_stockout_days - LAG(avg_stockout_days) OVER (ORDER BY report_quarter_start), 2) AS qoq_stockout_change_days
FROM quarterly_kpis
ORDER BY report_quarter_start;


-- Q5 (CTE + Window Function RANK PARTITION BY — Top & Bottom Counties Within Each Region):
-- Question: Within each Kenyan region, how do counties rank on composite primary
-- health readiness (Full Immunization % + Tracer Commodity Availability %)?
WITH county_scores AS (
    SELECT
        c.region,
        c.county_code,
        c.county_name,
        c.setting_type,
        ROUND(AVG(h.full_immunization_pct), 2) AS avg_imm_pct,
        ROUND(AVG(h.tracer_commodity_avail_pct), 2) AS avg_commodity_pct,
        ROUND((AVG(h.full_immunization_pct) + AVG(h.tracer_commodity_avail_pct)) / 2.0, 2) AS readiness_index
    FROM health_indicators h
    JOIN counties c ON h.county_code = c.county_code
    GROUP BY c.region, c.county_code, c.county_name, c.setting_type
)
SELECT
    region,
    county_name,
    setting_type,
    avg_imm_pct,
    avg_commodity_pct,
    readiness_index,
    RANK() OVER (PARTITION BY region ORDER BY readiness_index DESC) AS regional_rank
FROM county_scores
ORDER BY region, regional_rank;


-- Q6 (Community Health Promoter & SHA Enrollment Tier Stratification):
-- Question: Do counties with higher Community Health Promoter (CHP) density
-- (>= 12 CHPs per 10k population) achieve higher ANC4 and immunization coverage?
SELECT
    CASE
        WHEN c.chp_per_10k_pop >= 12.0 THEN 'High CHP Density (>= 12 / 10k)'
        WHEN c.chp_per_10k_pop >= 9.0  THEN 'Moderate CHP Density (9–11.9 / 10k)'
        ELSE 'Low CHP Density (< 9 / 10k)'
    END AS chp_density_tier,
    COUNT(DISTINCT c.county_code) AS counties,
    ROUND(AVG(c.sha_coverage_pct), 2) AS avg_sha_coverage_pct,
    ROUND(AVG(h.anc4_coverage_pct), 2) AS avg_anc4_pct,
    ROUND(AVG(h.skilled_birth_att_pct), 2) AS avg_sba_pct,
    ROUND(AVG(h.full_immunization_pct), 2) AS avg_immunization_pct
FROM health_indicators h
JOIN counties c ON h.county_code = c.county_code
GROUP BY chp_density_tier
ORDER BY avg_immunization_pct DESC;
