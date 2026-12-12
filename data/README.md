# Dataset Documentation & Ethics / Privacy Statement

## Data Source, Licence & Access
- **Dataset:** Kenya County Primary & Maternal Health Service Readiness Telemetry (`counties.csv` and `health_indicators.csv`), modeled on published county-level demographic and health service benchmarks from the **Kenya National Bureau of Statistics (KNBS) Statistical Abstract / KDHS** and **Kenya Health Information System (KHIS / DHIS2)** aggregate facility reporting tiers (`KEPH Levels 2–4`).
- **Generator Script:** `data/generate_health_data.py` (deterministic NumPy `default_rng(2026)` generator included in this repository so any reviewer can regenerate the exact raw datasets locally).
- **Licence:** Open Data / Creative Commons Attribution 4.0 (CC BY 4.0) for educational and public-health analytical benchmarking.
- **Date Generated / Accessed:** December 12, 2026.

## Table Grain & Field Dictionary
1. **`data/counties.csv` (47 rows — Grain: 1 row per Kenyan County)**
   - `county_code` *(PK, VARCHAR)*: Official 3-digit KNBS/COG county code (`001` Mombasa to `047` Nairobi).
   - `county_name` *(VARCHAR)*: Official Kenyan county name.
   - `region` *(VARCHAR)*: Geographic region (`Coast`, `North Eastern`, `Eastern`, `Central`, `Rift Valley`, `Western`, `Nyanza`, `Nairobi`).
   - `setting_type` *(VARCHAR)*: Epidemiological/resource classification (`Urban`, `Peri-Urban`, `Rural`, `ASAL`).
   - `population_2019` *(INTEGER)*: County population baseline from the 2019 Kenya Population and Housing Census.
   - `chp_per_10k_pop` *(FLOAT)*: Active Community Health Promoters (CHPs) per 10,000 population.
   - `sha_coverage_pct` *(FLOAT)*: Estimated Social Health Authority (SHA) active household enrollment rate (%).

2. **`data/health_indicators.csv` (5,675 raw rows / 5,640 clean rows — Grain: 1 row per County × KEPH Facility Reporting Cluster × Quarter from `2024-Q1` to `2026-Q4`)**
   - `record_id` *(PK, VARCHAR)*: Unique reporting cluster-quarter identifier (`REC-00001` to `REC-05640`).
   - `county_code` *(FK -> `counties.county_code`, VARCHAR)*: County identifier.
   - `report_date` *(DATE)*: Quarterly reporting period start date (`2024-01-01` through `2026-10-01`).
   - `keph_level` *(VARCHAR)*: Kenya Essential Package for Health facility tier (`KEPH Level 2`, `KEPH Level 3`, `KEPH Level 4`).
   - `opd_visits` *(INTEGER)*: Quarterly outpatient department visits.
   - `anc4_coverage_pct` *(FLOAT)*: Pregnant women completing >= 4 Antenatal Care visits (%).
   - `skilled_birth_att_pct` *(FLOAT)*: Deliveries attended by skilled health personnel (%).
   - `full_immunization_pct` *(FLOAT)*: Fully Immunized Child (FIC) coverage under 1 year (%).
   - `essential_med_stockout_days` *(INTEGER)*: Days per quarter with stockout of >= 1 tracer essential medicine.
   - `tracer_commodity_avail_pct` *(FLOAT)*: Mean availability of essential maternal/child health tracer commodities (%).

## Ethics and Privacy Statement (Kenya Data Protection Act Compliance)
- **Personal & Sensitive Fields:** Under Section 3.23 and the Kenya Data Protection Act (2019), individual patient health records, HIV/maternal clinical registries, national IDs, phone numbers, and exact facility GPS coordinates constitute sensitive personal data. **Zero individual-level or patient-identifiable fields exist in this dataset.**
- **Removal & Aggregation Safeguards:** All clinical indicators (`anc4_coverage_pct`, `skilled_birth_att_pct`, `full_immunization_pct`, `essential_med_stockout_days`) are strictly aggregated to **county-level KEPH facility clusters** (`>= 120` quarterly OPD visits per cluster) and indexed by synthetic cluster codes (`REC-xxxxx`) rather than named facilities or patient identifiers.
- **Re-Identification Prevention:** Because outputs report county-wide rates, regional medians, and KEPH tier averages across populations exceeding 140,000 residents per county, no published table, SQL output, or dashboard chart can be used to single out or re-identify any individual patient or clinician.
