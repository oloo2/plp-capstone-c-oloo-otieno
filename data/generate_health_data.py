import numpy as np
import pandas as pd

COUNTIES = [
    ("001", "Mombasa", "Coast", "Urban", 1208333),
    ("002", "Kwale", "Coast", "Rural", 866820),
    ("003", "Kilifi", "Coast", "Rural", 1453787),
    ("004", "Tana River", "Coast", "ASAL", 315943),
    ("005", "Lamu", "Coast", "ASAL", 143920),
    ("006", "Taita Taveta", "Coast", "Rural", 340671),
    ("007", "Garissa", "North Eastern", "ASAL", 841353),
    ("008", "Wajir", "North Eastern", "ASAL", 781263),
    ("009", "Mandera", "North Eastern", "ASAL", 867457),
    ("010", "Marsabit", "Eastern", "ASAL", 459785),
    ("011", "Isiolo", "Eastern", "ASAL", 268002),
    ("012", "Meru", "Eastern", "Rural", 1545714),
    ("013", "Tharaka-Nithi", "Eastern", "Rural", 393177),
    ("014", "Embu", "Eastern", "Rural", 608599),
    ("015", "Kitui", "Eastern", "ASAL", 1136187),
    ("016", "Machakos", "Eastern", "Peri-Urban", 1421932),
    ("017", "Makueni", "Eastern", "Rural", 987653),
    ("018", "Nyandarua", "Central", "Rural", 638289),
    ("019", "Nyeri", "Central", "Rural", 759164),
    ("020", "Kirinyaga", "Central", "Rural", 610411),
    ("021", "Muranga", "Central", "Rural", 1056640),
    ("022", "Kiambu", "Central", "Peri-Urban", 2417735),
    ("023", "Turkana", "Rift Valley", "ASAL", 926976),
    ("024", "West Pokot", "Rift Valley", "ASAL", 621241),
    ("025", "Samburu", "Rift Valley", "ASAL", 310327),
    ("026", "Trans Nzoia", "Rift Valley", "Rural", 990341),
    ("027", "Uasin Gishu", "Rift Valley", "Peri-Urban", 1163186),
    ("028", "Elgeyo-Marakwet", "Rift Valley", "Rural", 454480),
    ("029", "Nandi", "Rift Valley", "Rural", 885711),
    ("030", "Baringo", "Rift Valley", "ASAL", 666763),
    ("031", "Laikipia", "Rift Valley", "ASAL", 518560),
    ("032", "Nakuru", "Rift Valley", "Peri-Urban", 2162202),
    ("033", "Narok", "Rift Valley", "ASAL", 1157873),
    ("034", "Kajiado", "Rift Valley", "Peri-Urban", 1117840),
    ("035", "Kericho", "Rift Valley", "Rural", 901777),
    ("036", "Bomet", "Rift Valley", "Rural", 875689),
    ("037", "Kakamega", "Western", "Rural", 1867579),
    ("038", "Vihiga", "Western", "Rural", 590013),
    ("039", "Bungoma", "Western", "Rural", 1670570),
    ("040", "Busia", "Western", "Rural", 893681),
    ("041", "Siaya", "Nyanza", "Rural", 993183),
    ("042", "Kisumu", "Nyanza", "Urban", 1155574),
    ("043", "Homa Bay", "Nyanza", "Rural", 1131950),
    ("044", "Migori", "Nyanza", "Rural", 1116436),
    ("045", "Kisii", "Nyanza", "Rural", 1266860),
    ("046", "Nyamira", "Nyanza", "Rural", 605576),
    ("047", "Nairobi", "Nairobi", "Urban", 4397073),
]

def generate_datasets(seed: int = 2026):
    rng = np.random.default_rng(seed)

    counties_df = pd.DataFrame(
        COUNTIES,
        columns=["county_code", "county_name", "region", "setting_type", "population_2019"]
    )
    # Add baseline CHV density per 10k pop & SHA active enrollment rate (%)
    setting_chv = {"Urban": 14.5, "Peri-Urban": 11.8, "Rural": 9.4, "ASAL": 6.2}
    setting_sha = {"Urban": 48.0, "Peri-Urban": 39.0, "Rural": 29.0, "ASAL": 18.5}
    counties_df["chp_per_10k_pop"] = (
        counties_df["setting_type"].map(setting_chv) + rng.normal(0, 1.2, len(counties_df))
    ).round(1).clip(3.5, 22.0)
    counties_df["sha_coverage_pct"] = (
        counties_df["setting_type"].map(setting_sha) + rng.normal(0, 3.5, len(counties_df))
    ).round(1).clip(10.0, 65.0)

    # 12 reporting quarters (2024-Q1 to 2026-Q4) x 10 facility-reporting clusters per county = 5,640 rows
    quarters = pd.date_range("2024-01-01", periods=12, freq="QS")
    keph_levels = ["KEPH Level 2 (Dispensary)", "KEPH Level 3 (Health Centre)", "KEPH Level 4 (Sub-County Hospital)"]
    rows = []
    rec_id = 1

    base_imm = {"Urban": 88.0, "Peri-Urban": 83.5, "Rural": 77.0, "ASAL": 61.5}
    base_sba = {"Urban": 86.0, "Peri-Urban": 80.0, "Rural": 72.0, "ASAL": 54.0}
    base_stockout = {"Urban": 4.5, "Peri-Urban": 6.8, "Rural": 10.5, "ASAL": 17.5}

    for _, c in counties_df.iterrows():
        stype = c["setting_type"]
        for q_idx, q_date in enumerate(quarters):
            trend_boost = q_idx * 0.45  # gradual quarterly improvement
            for cluster in range(1, 11):
                keph = keph_levels[cluster % 3]
                keph_adj = 4.0 if "Level 4" in keph else (1.5 if "Level 3" in keph else -2.0)

                imm_rate = round(float(np.clip(
                    rng.normal(base_imm[stype] + keph_adj + trend_boost, 6.5), 35.0, 99.5
                )), 1)
                sba_rate = round(float(np.clip(
                    rng.normal(base_sba[stype] + keph_adj + trend_boost * 0.8, 7.2), 28.0, 99.0
                )), 1)
                anc4_rate = round(float(np.clip(
                    sba_rate - rng.normal(6.5, 3.0), 22.0, 96.0
                )), 1)
                stockout_days = int(np.clip(
                    round(rng.normal(base_stockout[stype] - keph_adj * 0.5 - q_idx * 0.15, 4.2)), 0, 45
                ))
                opd_visits = int(max(120, round(
                    (c["population_2019"] / 1000.0) * rng.uniform(1.8, 4.2) * (1.5 if "Level 4" in keph else 0.8)
                )))
                tracer_commodities_pct = round(float(np.clip(
                    100.0 - stockout_days * 1.4 + rng.normal(0, 3.0), 40.0, 100.0
                )), 1)

                rows.append({
                    "record_id": f"REC-{rec_id:05d}",
                    "county_code": c["county_code"],
                    "report_date": q_date.strftime("%Y-%m-%d"),
                    "keph_level": keph,
                    "opd_visits": opd_visits,
                    "anc4_coverage_pct": anc4_rate,
                    "skilled_birth_att_pct": sba_rate,
                    "full_immunization_pct": imm_rate,
                    "essential_med_stockout_days": stockout_days,
                    "tracer_commodity_avail_pct": tracer_commodities_pct,
                })
                rec_id += 1

    ind_df = pd.DataFrame(rows)

    # Inject controlled data quality anomalies for Phase 3 (6-dimension audit & cleaning.py)
    # 1. Completeness: inject ~2.5% missing values in anc4_coverage_pct and tracer_commodity_avail_pct
    miss_idx1 = rng.choice(ind_df.index, size=140, replace=False)
    miss_idx2 = rng.choice(ind_df.index, size=95, replace=False)
    ind_df.loc[miss_idx1, "anc4_coverage_pct"] = np.nan
    ind_df.loc[miss_idx2, "tracer_commodity_avail_pct"] = np.nan

    # 2. Validity / Accuracy: inject 28 impossible immunization rates (>100%) and 22 negative stockout days
    over_idx = rng.choice(ind_df.index, size=28, replace=False)
    ind_df.loc[over_idx, "full_immunization_pct"] = rng.uniform(104.0, 128.0, size=28).round(1)
    neg_idx = rng.choice(ind_df.index, size=22, replace=False)
    ind_df.loc[neg_idx, "essential_med_stockout_days"] = -rng.integers(1, 9, size=22)

    # 3. Consistency: inject casing/whitespace drift in keph_level on 45 rows
    drift_idx = rng.choice(ind_df.index, size=45, replace=False)
    ind_df.loc[drift_idx, "keph_level"] = ind_df.loc[drift_idx, "keph_level"].str.lower() + " "

    # 4. Timeliness: inject 18 future/erroneous date typos (e.g., 2029-01-01)
    bad_date_idx = rng.choice(ind_df.index, size=18, replace=False)
    ind_df.loc[bad_date_idx, "report_date"] = "2029-01-01"

    # 5. Uniqueness: append 35 exact duplicate rows
    dup_rows = ind_df.sample(n=35, random_state=seed)
    ind_df = pd.concat([ind_df, dup_rows], ignore_index=True)

    counties_df.to_csv("data/counties.csv", index=False)
    ind_df.to_csv("data/health_indicators.csv", index=False)
    print(f"Generated data/counties.csv ({len(counties_df)} rows) and data/health_indicators.csv ({len(ind_df)} rows).")

if __name__ == "__main__":
    generate_datasets()
