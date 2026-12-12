# Kenya County Primary & Maternal Health Service Readiness & Immunization Equity (`plp-capstone-c-oloo-otieno`)

## Business Problem & Stakeholder Context
- **Stakeholder:** Director of Primary Health Care & County Health Management Team (CHMT) Coordinators, Ministry of Health (Kenya).
- **Decision Informed:** How to allocate Q1–Q2 2027 essential medicine buffer stocks, cold-chain logistics, and Community Health Promoter (CHP) outreach budgets across Kenya’s 47 counties and KEPH facility tiers (`Levels 2–4`).
- **Success Criteria:** Reduce quarterly essential medicine stockouts to $\le 7.0$ days in Tier-1 deficit counties and lift county Full Immunization Coverage (FIC) toward the $\ge 80.0\%$ MoH national target.

## Key Findings
- **National Baseline (`2024–2026`):** Across **5,640 validated cluster-quarters** and **17,127,151 OPD visits**, mean Full Immunization Coverage is **77.56%** (29/47 counties $\ge 80\%$), Skilled Birth Attendance is **71.58%**, ANC 4+ is **65.05%**, and mean essential medicine stockouts are **10.43 days/quarter**.
- **Significant ASAL Equity Gap:** Non-ASAL counties outperform ASAL counties by **17.34 percentage points** in immunization coverage (**82.73%** vs. **65.39%**; Welch’s $t = 78.69$, $p < 0.0001$).
- **Supply Chain Bottleneck:** Mean stockout days correlate strongly and negatively with immunization coverage (**$r = -0.993$**, $R^2 = 98.7%$, $p < 0.0001$), isolating **14 Tier-1 Priority Counties** (`< 80%` immunization and `>= 12` stockout days).

## Tools & Tech Stack
- **Data Engineering & SQL:** Python 3, `pandas`, `numpy`, SQLite (`kenya_health.db`), SQL (`CTE`, `JOIN`, `GROUP BY ... HAVING`, `LAG`, `RANK`)
- **Statistics & Visualization:** `scipy.stats` (ANOVA, Welch’s t-test, Pearson/Spearman correlation, Chi-Square), `matplotlib`, `seaborn`
- **Reporting & Deliverables:** Jupyter Notebooks, `openpyxl` (Excel filterable workbook), PDF Visual Report & Demo Day Slide Deck

## Repository Structure
```text
plp-capstone-c-oloo-otieno/
├── README.md                        # Project overview, findings, structure & run instructions
├── requirements.txt                 # Exact Python dependencies
├── data/
│   ├── README.md                    # Data dictionary, source/licence & Ethics/Privacy statement
│   └── generate_health_data.py      # Deterministic dataset generator (seed 2026)
├── src/
│   ├── __init__.py
│   └── cleaning.py                  # Reusable 6-dimension cleaning function returning (clean_df, cleaning_log)
├── notebooks/
│   ├── 01_cleaning.ipynb            # 6-dimension audit, cleaning log & SQLite ingestion
│   ├── 02_eda.ipynb                 # Univariate, bivariate & segmentation EDA with charts
│   └── 03_analysis.ipynb            # SQL queries via pd.read_sql, KPI scorecard & statistical tests
├── sql/
│   └── queries.sql                  # 6 commented SQL queries (JOIN, HAVING, CTE, LAG, RANK)
└── reports/
    ├── executive_summary.md         # 1–2 page executive summary (Big Idea, findings, impact, limitations)
    ├── stakeholder_summary.xlsx     # Filterable Excel workbook for non-technical stakeholders
    ├── visual_report.pdf            # Multi-page visual dashboard & chart report
    └── slides.pdf                   # 9-slide Demo Day presentation deck (<= 10 slides)
```

## How to Run (Reproducible End-to-End)
```bash
# 1. Clone repository and enter directory
git clone https://github.com/oloo2/plp-capstone-c-oloo-otieno.git
cd plp-capstone-c-oloo-otieno

# 2. Create virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. Generate deterministic raw telemetry (seed 2026)
python data/generate_health_data.py

# 4. Execute all three notebooks in sequential order
jupyter nbconvert --to notebook --execute --inplace notebooks/01_cleaning.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/02_eda.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/03_analysis.ipynb
```

## Dashboard & Visual Report Links
- **Visual Report & Dashboard Export:** [`reports/visual_report.pdf`](reports/visual_report.pdf)
- **Demo Day Presentation Slides:** [`reports/slides.pdf`](reports/slides.pdf)
- **Interactive Stakeholder Workbook:** [`reports/stakeholder_summary.xlsx`](reports/stakeholder_summary.xlsx)

## Author
- **Name:** Fredrick Oloo Otieno (Oloo Otieno)
- **GitHub:** [@oloo2](https://github.com/oloo2)
- **Program:** Power Learn Project (PLP Academy) — Data Analytics with Python Capstone (Track C: Public Health)
