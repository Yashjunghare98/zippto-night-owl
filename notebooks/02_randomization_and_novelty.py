import pandas as pd
import numpy as np
from scipy import stats

print("Loading cleaned dataset...")
orders = pd.read_parquet("data/orders_cleaned.parquet")
customers = pd.read_csv("data/raw/customers.csv") if pd.io.common.file_exists("data/raw/customers.csv") else None

# Ensure week_num exists
if "week_num" not in orders.columns:
    orders["week_num"] = ((orders["created_at_ist"] - pd.Timestamp("2026-08-03")).dt.days // 7) + 1

# Filter strictly to users in the experiment (free_delivery vs control)
exp_orders = orders[orders["experiment_group"].isin(["free_delivery", "control"])].copy()
user_groups = exp_orders[["customer_id", "experiment_group"]].drop_duplicates("customer_id")

print("\n" + "=" * 60)
print("1. SAMPLE RATIO MISMATCH (SRM) CHECK")
print("=" * 60)
counts = user_groups["experiment_group"].value_counts()
n_treat = counts.get("free_delivery", 0)
n_ctrl = counts.get("control", 0)
chi2_srm, p_srm = stats.chisquare([n_treat, n_ctrl])
print(f"free_delivery users : {n_treat:,}")
print(f"control users       : {n_ctrl:,}")
print(f"Split ratio         : {n_treat/(n_treat+n_ctrl)*100:.2f}% / {n_ctrl/(n_treat+n_ctrl)*100:.2f}%")
print(f"Chi-square SRM      : chi2 = {chi2_srm:.4f}, p = {p_srm:.4f}")
print("Verdict             :", "PASS (Balanced 50/50 split)" if p_srm >= 0.01 else "WARNING (Possible SRM)")

print("\n" + "=" * 60)
print("2. CITY BALANCE CHECK (CHI-SQUARE TEST)")
print("=" * 60)
# Map each user to their primary city
user_city = exp_orders.groupby("customer_id")["city_clean"].agg(lambda x: x.mode().iloc[0]).reset_index()
balance_df = user_groups.merge(user_city, on="customer_id", how="left")

city_ct = pd.crosstab(balance_df["city_clean"], balance_df["experiment_group"])
chi2_city, p_city, _, _ = stats.chi2_contingency(city_ct)
print(city_ct)
print(f"\nCity Chi-square     : chi2 = {chi2_city:.4f}, p = {p_city:.4f}")
print("Verdict             :", "PASS (Evenly distributed across cities)" if p_city >= 0.05 else "WARNING (City imbalance detected)")

print("\n" + "=" * 60)
print("3. PRE-LAUNCH DAY ORDER BALANCE (W1-W8, DELIVERED)")
print("=" * 60)
pre_day = orders[(orders["status"] == "DELIVERED") & (~orders["since_launch"]) & (~orders["is_night"])]
pre_counts = pre_day.groupby("customer_id")["order_id"].nunique().rename("pre_day_orders").reset_index()
balance_df = balance_df.merge(pre_counts, on="customer_id", how="left").fillna({"pre_day_orders": 0})

treat_pre = balance_df[balance_df["experiment_group"] == "free_delivery"]["pre_day_orders"]
ctrl_pre = balance_df[balance_df["experiment_group"] == "control"]["pre_day_orders"]
t_pre, p_pre = stats.ttest_ind(treat_pre, ctrl_pre, equal_var=False)

print(f"free_delivery mean pre-launch day orders : {treat_pre.mean():.4f}")
print(f"control mean pre-launch day orders       : {ctrl_pre.mean():.4f}")
print(f"Welch t-test                             : t = {t_pre:.4f}, p = {p_pre:.4f}")
print("Verdict                                  :", "PASS (No pre-experiment bias)" if p_pre >= 0.05 else "WARNING (Pre-launch difference)")

print("\n" + "=" * 60)
print("4. WEEKLY NOVELTY CHECK (POST-LAUNCH NIGHT ORDERS, W9-W16)")
print("=" * 60)
post_night = orders[
    (orders["status"] == "DELIVERED") &
    (orders["since_launch"]) &
    (orders["is_night"]) &
    (orders["experiment_group"].isin(["free_delivery", "control"]))
]
weekly = post_night.groupby(["week_num", "experiment_group"])["order_id"].nunique().unstack(fill_value=0)
weekly["lift_pct"] = ((weekly["free_delivery"] - weekly["control"]) / weekly["control"]) * 100
print(weekly.round(2))

# Save balance summary CSV for report/dashboard reference
summary_rows = [
    {"Check": "Sample Ratio (50/50)", "Statistic": f"chi2={chi2_srm:.3f}", "p_value": round(p_srm, 4), "Result": "PASS" if p_srm >= 0.01 else "CHECK"},
    {"Check": "City Distribution", "Statistic": f"chi2={chi2_city:.3f}", "p_value": round(p_city, 4), "Result": "PASS" if p_city >= 0.05 else "CHECK"},
    {"Check": "Pre-Launch Day Orders", "Statistic": f"t={t_pre:.3f}", "p_value": round(p_pre, 4), "Result": "PASS" if p_pre >= 0.05 else "CHECK"},
]
pd.DataFrame(summary_rows).to_csv("data/m4_balance_summary.csv", index=False)
print("\nSaved summary to data/m4_balance_summary.csv")