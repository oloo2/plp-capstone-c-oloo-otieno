"""Reusable six-dimension data quality audit and cleaning pipeline for Kenya health telemetry."""

from __future__ import annotations
from typing import Iterable, Optional
import pandas as pd


def clean_health_indicators(
    df: pd.DataFrame,
    valid_codes: Optional[Iterable[str]] = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Audit and clean raw Kenya county health facility-cluster telemetry across six quality dimensions.

    Parameters
    ----------
    df : pd.DataFrame
        Raw facility-cluster quarterly telemetry dataframe.
    valid_codes : Optional[Iterable[str]], default None
        Optional collection of valid 3-digit county_code strings for referential integrity filtering.

    Returns
    -------
    tuple[pd.DataFrame, pd.DataFrame]
        (clean_df, cleaning_log) where clean_df is the validated dataframe and cleaning_log
        records every audit dimension, rule applied, row count affected, and rationale.
    """
    clean_df = df.copy()
    log_entries: list[dict] = []

    # 1. UNIQUENESS: Remove exact duplicate record_id rows from batch sync retries
    dup_count = int(clean_df.duplicated(subset=["record_id"]).sum())
    if dup_count > 0:
        clean_df = clean_df.drop_duplicates(subset=["record_id"], keep="first").reset_index(drop=True)
    log_entries.append({
        "dimension": "1. Uniqueness",
        "column": "record_id",
        "issue_detected": "Exact duplicate record_id submissions from batch sync retries",
        "rows_affected": dup_count,
        "action_taken": "Dropped duplicate record_id rows keeping first submission",
    })

    # 2. CONSISTENCY: Standardize casing & whitespace drift in keph_level, county_code, and quarter
    raw_keph = clean_df["keph_level"].astype(str)
    standardized_keph = (
        raw_keph.str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .str.replace(r"(?i)^level\s*2$", "Level 2", regex=True)
        .str.replace(r"(?i)^level\s*3$", "Level 3", regex=True)
        .str.replace(r"(?i)^level\s*4$", "Level 4", regex=True)
    )
    inconsistent_count = int((raw_keph != standardized_keph).sum())
    clean_df["keph_level"] = standardized_keph
    if "county_code" in clean_df.columns:
        clean_df["county_code"] = clean_df["county_code"].astype(str).str.strip().str.zfill(3)
    if "quarter" in clean_df.columns:
        clean_df["quarter"] = clean_df["quarter"].astype(str).str.strip().str.upper()
    log_entries.append({
        "dimension": "2. Consistency",
        "column": "keph_level, county_code, quarter",
        "issue_detected": "Lowercase/whitespace drift in facility tier and code labels",
        "rows_affected": inconsistent_count,
        "action_taken": "Normalized whitespace, zero-padded county_code, and standardized casing",
    })

    # Optional Referential Integrity check against valid_codes
    if valid_codes is not None and "county_code" in clean_df.columns:
        valid_set = {str(c).strip().zfill(3) for c in valid_codes}
        orphan_mask = ~clean_df["county_code"].isin(valid_set)
        orphan_count = int(orphan_mask.sum())
        if orphan_count > 0:
            clean_df = clean_df.loc[~orphan_mask].reset_index(drop=True)
        log_entries.append({
            "dimension": "2b. Referential Integrity",
            "column": "county_code",
            "issue_detected": "Orphan county_code foreign keys absent from counties master table",
            "rows_affected": orphan_count,
            "action_taken": "Removed orphan records failing foreign-key lookup",
        })

    # 3. TIMELINESS: Exclude future-dated records outside the 2024-Q1 to 2026-Q4 window
    parsed_dates = pd.to_datetime(clean_df["report_date"], errors="coerce")
    future_mask = (parsed_dates < "2024-01-01") | (parsed_dates > "2026-12-31") | parsed_dates.isna()
    timeliness_count = int(future_mask.sum())
    if timeliness_count > 0:
        clean_df = clean_df.loc[~future_mask].reset_index(drop=True)
    log_entries.append({
        "dimension": "3. Timeliness",
        "column": "report_date",
        "issue_detected": "Out-of-window or future-dated records outside 2024-01-01..2026-12-31",
        "rows_affected": timeliness_count,
        "action_taken": "Excluded out-of-window records to protect longitudinal trend integrity",
    })

    # 4. VALIDITY: Winsorize denominator-inflated percentage metrics (> 100%) to 100.0%
    pct_cols = ["anc4_coverage_pct", "skilled_birth_att_pct", "full_immunization_pct", "tracer_commodity_avail_pct"]
    over_100_total = 0
    for col in pct_cols:
        if col in clean_df.columns:
            over_mask = clean_df[col] > 100.0
            over_100_total += int(over_mask.sum())
            clean_df.loc[over_mask, col] = 100.0
    log_entries.append({
        "dimension": "4. Validity",
        "column": ", ".join(pct_cols),
        "issue_detected": "Denominator-inflated coverage percentages exceeding 100.0%",
        "rows_affected": over_100_total,
        "action_taken": "Winsorized rates > 100.0% to 100.0% ceiling",
    })

    # 5. ACCURACY: Clamp impossible negative stockout days (< 0) to 0.0
    neg_stock_mask = clean_df["essential_med_stockout_days"] < 0
    neg_stock_count = int(neg_stock_mask.sum())
    if neg_stock_count > 0:
        clean_df.loc[neg_stock_mask, "essential_med_stockout_days"] = 0.0
    log_entries.append({
        "dimension": "5. Accuracy",
        "column": "essential_med_stockout_days",
        "issue_detected": "Physically impossible negative stockout day entries (< 0)",
        "rows_affected": neg_stock_count,
        "action_taken": "Clamped negative stockout days to 0.0",
    })

    # 6. COMPLETENESS: Impute missing clinical/commodity indicators via County x KEPH Level median
    impute_cols = [c for c in ["anc4_coverage_pct", "tracer_commodity_avail_pct", "skilled_birth_att_pct", "full_immunization_pct"] if c in clean_df.columns]
    missing_total = int(clean_df[impute_cols].isna().sum().sum())
    for col in impute_cols:
        if clean_df[col].isna().any():
            group_medians = clean_df.groupby(["county_code", "keph_level"])[col].transform("median")
            clean_df[col] = clean_df[col].fillna(group_medians).fillna(clean_df[col].median())
    log_entries.append({
        "dimension": "6. Completeness",
        "column": ", ".join(impute_cols),
        "issue_detected": "Missing quarterly indicator values across reporting clusters",
        "rows_affected": missing_total,
        "action_taken": "Imputed using County x KEPH Level stratum medians",
    })

    cleaning_log = pd.DataFrame(log_entries)
    return clean_df, cleaning_log
