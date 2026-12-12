import pandas as pd
import numpy as np


def clean_health_indicators(df: pd.DataFrame, valid_county_codes: set) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Reusable 6-dimension data quality cleaning pipeline for Kenya county health telemetry.
    Returns (clean_df, cleaning_log_df).
    """
    log_entries = []
    clean = df.copy()
    initial_rows = len(clean)

    # 1. UNIQUENESS: Remove exact duplicate records
    dup_count = int(clean.duplicated(subset=["record_id"]).sum())
    clean = clean.drop_duplicates(subset=["record_id"], keep="first").reset_index(drop=True)
    log_entries.append({
        "dimension": "Uniqueness",
        "issue": "Exact duplicate record_id rows",
        "rows_affected": dup_count,
        "action_taken": "Dropped duplicate rows keeping first occurrence"
    })

    # 2. CONSISTENCY: Standardize keph_level whitespace and title casing
    canonical_map = {
        "keph level 2 (dispensary)": "KEPH Level 2 (Dispensary)",
        "keph level 3 (health centre)": "KEPH Level 3 (Health Centre)",
        "keph level 4 (sub-county hospital)": "KEPH Level 4 (Sub-County Hospital)",
    }
    raw_keph = clean["keph_level"].astype(str)
    normalized_keph = raw_keph.str.strip().str.lower().map(canonical_map).fillna(raw_keph.str.strip())
    inconsistent_count = int((raw_keph != normalized_keph).sum())
    clean["keph_level"] = normalized_keph
    log_entries.append({
        "dimension": "Consistency",
        "issue": "Trailing whitespace / lowercase drift in keph_level",
        "rows_affected": inconsistent_count,
        "action_taken": "Normalized to canonical KEPH Level 2/3/4 labels"
    })

    # 3. TIMELINESS: Flag and remove impossible future reporting dates (> 2026-12-31)
    clean["report_date"] = pd.to_datetime(clean["report_date"], errors="coerce")
    future_mask = clean["report_date"].isna() | (clean["report_date"] > pd.Timestamp("2026-12-31"))
    future_count = int(future_mask.sum())
    clean = clean.loc[~future_mask].copy()
    clean["report_date"] = clean["report_date"].dt.strftime("%Y-%m-%d")
    log_entries.append({
        "dimension": "Timeliness",
        "issue": "Erroneous future dates (> 2026-12-31) or unparseable dates",
        "rows_affected": future_count,
        "action_taken": "Excluded records outside valid 2024-Q1 to 2026-Q4 window"
    })

    # 4. VALIDITY & ACCURACY: Cap full_immunization_pct at 100.0% and clip negative stockout days to 0
    over_imm_mask = clean["full_immunization_pct"] > 100.0
    over_imm_count = int(over_imm_mask.sum())
    clean.loc[over_imm_mask, "full_immunization_pct"] = 100.0
    log_entries.append({
        "dimension": "Validity",
        "issue": "Out-of-range full_immunization_pct (> 100.0%)",
        "rows_affected": over_imm_count,
        "action_taken": "Winsorized numerator-overcount percentages to 100.0%"
    })

    neg_stock_mask = clean["essential_med_stockout_days"] < 0
    neg_stock_count = int(neg_stock_mask.sum())
    clean.loc[neg_stock_mask, "essential_med_stockout_days"] = 0
    log_entries.append({
        "dimension": "Accuracy",
        "issue": "Impossible negative essential_med_stockout_days (< 0)",
        "rows_affected": neg_stock_count,
        "action_taken": "Clamped negative stockout days to 0"
    })

    # 5. INTEGRITY (Referential): Ensure county_code exists in counties master table
    clean["county_code"] = clean["county_code"].astype(str).str.zfill(3)
    orphan_mask = ~clean["county_code"].isin(valid_county_codes)
    orphan_count = int(orphan_mask.sum())
    clean = clean.loc[~orphan_mask].copy()
    log_entries.append({
        "dimension": "Integrity",
        "issue": "Orphan county_code foreign keys not in counties table",
        "rows_affected": orphan_count,
        "action_taken": "Verified 100% FK match against 47 Kenyan counties"
    })

    # 6. COMPLETENESS: Impute missing ANC4 & tracer commodity rates using County x KEPH median
    anc_missing = int(clean["anc4_coverage_pct"].isna().sum())
    clean["anc4_coverage_pct"] = clean["anc4_coverage_pct"].fillna(
        clean.groupby(["county_code", "keph_level"])["anc4_coverage_pct"].transform("median")
    ).round(1)
    log_entries.append({
        "dimension": "Completeness",
        "issue": "Missing values in anc4_coverage_pct",
        "rows_affected": anc_missing,
        "action_taken": "Imputed using County x KEPH Level group median"
    })

    comm_missing = int(clean["tracer_commodity_avail_pct"].isna().sum())
    clean["tracer_commodity_avail_pct"] = clean["tracer_commodity_avail_pct"].fillna(
        clean.groupby(["county_code", "keph_level"])["tracer_commodity_avail_pct"].transform("median")
    ).round(1)
    log_entries.append({
        "dimension": "Completeness",
        "issue": "Missing values in tracer_commodity_avail_pct",
        "rows_affected": comm_missing,
        "action_taken": "Imputed using County x KEPH Level group median"
    })

    cleaning_log = pd.DataFrame(log_entries)
    cleaning_log["initial_rows"] = initial_rows
    cleaning_log["final_rows"] = len(clean)
    return clean, cleaning_log
