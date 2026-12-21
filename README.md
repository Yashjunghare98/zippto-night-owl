# Zippto Night Owl: Are Late-Night Orders Making or Losing Money?

**India AI Open — Round 2 (Data Analyst - Gen AI Build)**  
Author: **Yash Gajanan Junghare** | [Live Dashboard](https://zippto-night-owl-kwmzmt2yqqgwzwufwffa7f.streamlit.app)

## 📸 Dashboard Preview

### Unit Economics & KPI Overview (M2)
![Unit Economics Dashboard](assets/screenshots/dashboard_overview.png)

### Experiment Readout & Novelty Check (M4)
![Experiment and Novelty Check](assets/screenshots/experiment_novelty.png)

### 4-Week Demand Forecast & Halo Analysis (Bonus)
![Forecast and Halo Bonus](assets/screenshots/forecast_halo.png)

### M1 Data Quality & Pipeline Engine
![Data Quality Audit](assets/screenshots/data_audit_m1.png)

## Key Findings (Since Launch: 28 Sep 2026)
- **Delivered Orders (16 weeks):** `316,981` (cleaned from `340,249` raw rows)
- **Night Order Share:** `16.89%` (`29,343` / `173,726`)
- **Contribution Margin / Order:** **Night `-₹21.52`** vs. **Day `+₹97.17`** (incl. `₹2,060,800` fixed night store cost across 16 night-enabled stores × 56 nights × ₹2,300)
- **City Breakdown (Night CM/order):** Bengaluru `-₹1.77`, Mumbai `-₹9.41`, Gurugram `-₹50.65`, Hyderabad `-₹52.14`
- **Free Delivery Experiment:** `+14.85%` lift (`0.7467` vs `0.6501` night orders/user, `t = 6.39, p = 1.66e-10`)
- **Night Repeat Rate:** `85.72%`

## Structure
- `notebooks/01_pipeline_and_answers.py` — M1 Data Quality Audit, M2 Unit Economics, M3 12 Business Questions, M4 Experiment Significance
- `sql/answers_12_questions.sql` — DuckDB/PostgreSQL queries matching all 12 business questions
- `app/dashboard.py` — Interactive Streamlit + Plotly dashboard (M5 + Bonus Forecast, Halo Effect, and Ask the Data chat)
- `report/CFO_MEMO_AND_REPORT.md` — M6 1-page CFO Memo, M3 Answer Table, and M7 AI Judgment
- `data/m1_audit_log.csv` — Exact before/after counts for every cleaning step
- `data/orders_cleaned.parquet` — Cleaned, IST-normalized dataset used by the live dashboard