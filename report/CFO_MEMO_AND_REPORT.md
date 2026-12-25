# Zippto Night Owl — Executive Report & 1-Page CFO Memo

**Author:** Yash Gajanan Junghare | **India AI Open — Round 2 (Data Analyst - Build)**  
**Dashboard:** [Open Live Dashboard](https://zippto-night-owl-kwmzmt2yqqgwzwufwffa7f.streamlit.app)

---

## M6: CFO Memo (1 Page)

**To:** CFO & VP Growth, Zippto  
**Date:** December 21, 2026  
**Subject:** Decision on Midnight-to-4 AM Delivery (“Night Owl”)

### Decision
**Do NOT shut down Night Owl — selectively restructure it.** Keep night delivery live in **Bengaluru and Mumbai** (near break-even), pause or consolidate **Hyderabad and Gurugram** down to 1–2 hub stores per city, and **replace blanket free delivery with a minimum-order-value (MOV) threshold (₹550+)** to push contribution margin positive.

### Three Pieces of Evidence
1. **Unit economics are negative overall, but highly city-specific:** Across 29,343 night orders since launch (Sep 28 – Nov 22, 2026), contribution margin is **-₹21.52/order** vs. **+₹97.17/order** during the day — largely driven by ₹58/order rider cost (vs. ₹34 day), lower AOV (₹475.08 vs. ₹575.30), and **₹2,060,800** in fixed night store costs (`16 stores × 56 nights × ₹2,300`). However, **Bengaluru (-₹1.77/order)** and **Mumbai (-₹9.41/order)** are close to break-even, while **Hyderabad (-₹52.14/order)** and **Gurugram (-₹50.65/order)** account for the bulk of the cash burn.
2. **Night demand is real and sticky:** Night orders are **16.89%** of all post-launch volume, on-time delivery is **80.31%** (outperforming day’s **66.58%**), and the **night repeat rate is 85.72%**, confirming strong habit formation.
3. **Free delivery works statistically, but subsidizes small baskets:** The free-delivery experiment lifted night orders per user by **+14.85%** (`0.7467` vs. `0.6501`, `t = 6.39, p = 1.66e-10`, 95% CI `[+0.0670, +0.1262]`). However, waiving the delivery fee on low-AOV baskets deepens per-order losses.

### Key Risks
- **Night refund rate is 2.2× higher than day (`3.71%` vs. `1.66%`):** Missing/damaged items at night erode margin; fixing fulfillment quality is a fast win.
- **Novelty decay vs. sustained lift:** While the pooled experiment shows **+14.85%**, weekly tracking reveals heavy front-loading—surging **+37.85% (W9)** and **+28.38% (W10)** before tapering to **+0.91% by W16**.
- **Zero-order store-nights:** Keeping low-volume stores open from 00:00–04:00 IST locks in `₹2,300/store/night` regardless of demand.

---

## M3: The 12 Business Questions — Answer Table

| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** |
| 2 | Net GMV by city since launch (ranked) | **1.** Bengaluru `₹32,119,888.75`, **2.** Mumbai `₹29,161,024.59`, **3.** Gurugram `₹17,013,914.02`, **4.** Hyderabad `₹16,812,980.89` |
| 3 | Night share of orders since launch (%) | **16.89%** (`29,343` / `173,726`) |
| 4 | AOV (GMV) since launch | Night: **₹475.08** \| Day: **₹575.30** |
| 5 | On-time % since launch | Night: **80.31%** \| Day: **66.58%** |
| 6 | Contribution margin / order since launch | Night: **-₹21.52** \| Day: **+₹97.17** |
| 7 | City with most negative night CM/order | **Hyderabad (-₹52.14)** (Gurugram `-₹50.65`, Mumbai `-₹9.41`, Bengaluru `-₹1.77`) |
| 8 | Night repeat rate (2+ night orders) | **85.72%** |
| 9 | Refund rate (refunded GMV % of GMV) | Night: **3.71%** \| Day: **1.66%** |
| 10 | Duplicate order rows removed | **3,702** |
| 11 | Raw rows stamped in UTC (`legacy_pos`) | **102,224** |
| 12 | Experiment night orders/user & % lift | Free delivery: **0.7467** \| Control: **0.6501** \| Lift: **+14.85%** (`p = 1.66e-10`) |

---

## M4: Randomization Balance & Novelty Decay Audit

### 1. Randomization Balance Checks (Pre-Experiment Integrity)
All three validity checks confirm the `free_delivery` (20,339 users) vs. `control` (20,063 users) split was unbiased before launch:

| Balance Check | Statistic | p-value | Verdict |
| :--- | :--- | :---: | :---: |
| **Sample Ratio (50/50 SRM)** | `chi2 = 1.8855` (50.34% / 49.66%) | `0.1697` | **PASS** |
| **City Distribution** | `chi2 = 3.2682` | `0.3521` | **PASS** |
| **Pre-Launch Day Orders (W1–W8)** | `t = -0.7353` (3.53 vs. 3.56 orders) | `0.4621` | **PASS** |

**City-Level User Allocation:**

| City | Control Users | Free Delivery Users |
| :--- | :---: | :---: |
| Bengaluru | 6,800 | 6,999 |
| Gurugram | 3,665 | 3,599 |
| Hyderabad | 3,598 | 3,598 |
| Mumbai | 6,000 | 6,143 |

### 2. Weekly Novelty Effect Check (W9–W16 Delivered Night Orders)
While the pooled experiment showed a **+14.85%** lift, weekly tracking reveals a clear **novelty decay**:

| Week | Control | Free Delivery | Lift (%) |
| :---: | :---: | :---: | :---: |
| **W9** | 1,659 | 2,287 | **+37.85%** |
| **W10** | 1,649 | 2,117 | **+28.38%** |
| **W11** | 1,779 | 2,012 | +13.10% |
| **W12** | 1,652 | 1,908 | +15.50% |
| **W13** | 1,675 | 1,863 | +11.22% |
| **W14** | 1,703 | 1,934 | +13.56% |
| **W15** | 1,711 | 1,856 | +8.47% |
| **W16** | 1,761 | 1,777 | **+0.91%** |

**Strategic Takeaway:** Do **not** underwrite permanent free night delivery on the pooled **+14.85%** lift. Demand surged in W9–W10 (+28% to +38%) due to promo novelty before tapering to **+0.91% by W16**, while the subsidy directly erodes contribution margin.

---

## M7: AI Judgment
- **Where AI helped:** Accelerated schema inspection, Streamlit/Plotly dashboard scaffolding, and Welch's t-test + Holt-Winters forecast implementation.
- **How I verified it:** Cross-checked every metric in Python (`notebooks/01_pipeline_and_answers.py`) against standalone SQL queries (`sql/answers_12_questions.sql`), audited row counts before and after every cleaning step in `data/m1_audit_log.csv`, and tested the live deployed dashboard in an incognito window.
- **One place AI was wrong (and how I caught it):** On the initial dataset download step, the AI-suggested PowerShell URL returned a `404 Not Found` because the portal served the updated `v1.1` archive (`zippto_night_owl_v1.1.zip`). Additionally, naively grouping night store costs by `orders` would undercount fixed costs for store-nights with zero orders—explicitly checking `cost_sheet.json` ensured we calculated `16 stores × 56 nights × ₹2,300 = ₹2,060,800`.