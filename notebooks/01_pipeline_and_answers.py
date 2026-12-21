import json
import pandas as pd
import numpy as np
import duckdb
from scipy import stats

print("=== LOADING RAW DATA ===")
orders = pd.read_csv("data/raw/orders.csv", low_memory=False)
customers = pd.read_csv("data/raw/customers.csv")
stores = pd.read_csv("data/raw/stores.csv")
riders = pd.read_csv("data/raw/riders.csv")
exp = pd.read_csv("data/raw/experiment_assignment.csv")
rider_cost = pd.read_csv("data/raw/cost_rider_by_hour.csv")
with open("data/raw/cost_sheet.json") as f:
    cost_sheet = json.load(f)

raw_rows = len(orders)
audit_log = []

# 1. Check UTC rows BEFORE deduplication (Question 11)
utc_mask_raw = orders["source_system"] == "legacy_pos"
utc_raw_count = int(utc_mask_raw.sum())
audit_log.append({
    "issue": "Mixed UTC/IST Timestamps (legacy_pos in UTC)",
    "rows_affected": utc_raw_count,
    "before_count": raw_rows,
    "after_count": raw_rows,
    "fix": "Converted legacy_pos UTC timestamps (+05:30) to IST before midnight window classification"
})

# 2. City standardization
CITY_MAP = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
dirty_city_mask = orders["city"].str.strip().isin(
    ["Bombay", "mumbai", "bengaluru", "Bangalore", "BLR", "Gurgaon", "gurugram", "hyderabad", "Hyd"]
)
dirty_city_count = int(dirty_city_mask.sum())
orders["city_clean"] = orders["city"].str.strip().str.lower().map(CITY_MAP)
audit_log.append({
    "issue": "Inconsistent City Spellings (13 raw variants -> 4 canonical)",
    "rows_affected": dirty_city_count,
    "before_count": raw_rows,
    "after_count": raw_rows,
    "fix": "Mapped variants (Bombay/mumbai->Mumbai, BLR/Bangalore->Bengaluru, Gurgaon->Gurugram, Hyd->Hyderabad)"
})

# 3. Remove exact/duplicate order rows (keep first per order_id + status)
before_dedup = len(orders)
orders = orders.drop_duplicates(subset=["order_id", "status"], keep="first").copy()
dup_removed = before_dedup - len(orders)
audit_log.append({
    "issue": "Duplicate Order Rows (same order_id & status)",
    "rows_affected": dup_removed,
    "before_count": before_dedup,
    "after_count": len(orders),
    "fix": "Dropped duplicate rows keeping first occurrence on (order_id, status)"
})

# 4. Remove test orders
before_test = len(orders)
test_count = int(orders["is_test"].fillna(False).astype(bool).sum())
orders = orders[~orders["is_test"].fillna(False).astype(bool)].copy()
audit_log.append({
    "issue": "Test Orders (is_test == True)",
    "rows_affected": test_count,
    "before_count": before_test,
    "after_count": len(orders),
    "fix": "Filtered out all rows where is_test == True"
})

# 5. Parse timestamps cleanly to IST (naive IST wall-clock time)
is_utc = orders["source_system"] == "legacy_pos"
ts_ist = pd.Series(pd.NaT, index=orders.index, dtype="datetime64[ns]")
ts_ist.loc[is_utc] = (
    pd.to_datetime(orders.loc[is_utc, "created_at"], utc=True)
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)
ts_ist.loc[~is_utc] = pd.to_datetime(orders.loc[~is_utc, "created_at"])
orders["created_at_ist"] = ts_ist
orders["hour_ist"] = orders["created_at_ist"].dt.hour
orders["order_date_ist"] = orders["created_at_ist"].dt.date
orders["is_night"] = orders["hour_ist"].between(0, 3)  # 00:00 to 03:59 IST
launch_dt = pd.Timestamp("2026-09-28 00:00:00")
orders["since_launch"] = orders["created_at_ist"] >= launch_dt

# 6. Merge rider cost & experiment group
orders = orders.merge(rider_cost, left_on="hour_ist", right_on="hour", how="left").drop(columns=["hour"])
orders = orders.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
orders["experiment_group"] = orders["experiment_group"].fillna("unassigned")

# 7. Save cleaned dataset & audit log
audit_df = pd.DataFrame(audit_log)
refund_rows = int((orders["status"] == "REFUNDED").sum())
cancel_rows = int((orders["status"] == "CANCELLED").sum())
audit_df = pd.concat([audit_df, pd.DataFrame([
    {
        "issue": "Refund Rows (negative GMV linked by order_id)",
        "rows_affected": refund_rows,
        "before_count": len(orders),
        "after_count": len(orders),
        "fix": "Retained as separate REFUNDED ledger rows; netted against DELIVERED GMV via order_id"
    },
    {
        "issue": "Cancelled Orders (status == CANCELLED)",
        "rows_affected": cancel_rows,
        "before_count": len(orders),
        "after_count": int((orders["status"] == "DELIVERED").sum()),
        "fix": "Excluded from delivered order metrics per business definitions"
    }
])], ignore_index=True)

audit_df.to_csv("data/m1_audit_log.csv", index=False)
orders.to_parquet("data/orders_cleaned.parquet", index=False)

print("\n=== M1 DATA QUALITY AUDIT LOG ===")
print(audit_df.to_string(index=False))

# 8. Compute exact date span for night store cost (including 0-order nights!)
delivered = orders[orders["status"] == "DELIVERED"].copy()
refunds = orders[orders["status"] == "REFUNDED"].copy()

min_night_date = delivered.loc[delivered["since_launch"], "order_date_ist"].min()
max_night_date = delivered.loc[delivered["since_launch"], "order_date_ist"].max()
total_nights_since_launch = (pd.Timestamp(max_night_date) - pd.Timestamp("2026-09-28")).days + 1
n_night_stores = int(stores["night_enabled"].sum())
total_night_store_cost = n_night_stores * total_nights_since_launch * cost_sheet["night_store_cost_per_store_per_night_inr"]

print(f"\n=== NIGHT STORE COST CALCULATION ===")
print(f"Launch date: 2026-09-28 | Last order date: {max_night_date} | Total nights: {total_nights_since_launch}")
print(f"Night-enabled stores: {n_night_stores} | Cost/store/night: ₹{cost_sheet['night_store_cost_per_store_per_night_inr']:,.0f}")
print(f"TOTAL NIGHT STORE COST (incl. 0-order nights): ₹{total_night_store_cost:,.2f}")

# 9. Unit economics per delivered order (since launch)
sl_del = delivered[delivered["since_launch"]].copy()
sl_ref = refunds[refunds["since_launch"]].copy()

# Net revenue formula from cost_sheet.json: 22% of (GMV - discount) + delivery fee
gm_pct = cost_sheet["gross_margin_on_goods"]
pkg_cost = cost_sheet["packaging_cost_per_order"]
sl_del["net_revenue"] = gm_pct * (sl_del["gmv"] - sl_del["discount"]) + sl_del["delivery_fee"]
sl_del["var_margin"] = sl_del["net_revenue"] - sl_del["rider_cost_per_order"] - pkg_cost
sl_del["is_on_time"] = sl_del["delivered_minutes"] <= sl_del["promised_minutes"]

# Answer all 12 questions
q1_delivered_16w = len(delivered)

# Q2: Net GMV by city since launch (DELIVERED GMV + negative REFUNDED GMV)
gmv_by_city = sl_del.groupby("city_clean")["gmv"].sum()
ref_by_city = sl_ref.groupby("city_clean")["gmv"].sum().reindex(gmv_by_city.index, fill_value=0)
net_gmv_city = (gmv_by_city + ref_by_city).sort_values(ascending=False)

# Q3: Night order share since launch
night_del = sl_del[sl_del["is_night"]]
day_del = sl_del[~sl_del["is_night"]]
q3_night_share = len(night_del) / len(sl_del) * 100

# Q4: AOV (GMV)
q4_night_aov = night_del["gmv"].mean()
q4_day_aov = day_del["gmv"].mean()

# Q5: On-time %
q5_night_ontime = night_del["is_on_time"].mean() * 100
q5_day_ontime = day_del["is_on_time"].mean() * 100

# Q6: Contribution margin per order (incl. fixed night store cost for night orders)
night_cm_per_order = (night_del["var_margin"].sum() - total_night_store_cost) / len(night_del)
day_cm_per_order = day_del["var_margin"].mean()

# Q7: Contribution margin per night order by city (4 night stores per city)
city_cm = {}
for city in stores["city"].unique():
    c_stores = int(stores[(stores["city"] == city) & (stores["night_enabled"])].shape[0])
    c_fixed = c_stores * total_nights_since_launch * cost_sheet["night_store_cost_per_store_per_night_inr"]
    c_orders = night_del[night_del["city_clean"] == city]
    city_cm[city] = (c_orders["var_margin"].sum() - c_fixed) / len(c_orders)
city_cm_series = pd.Series(city_cm).sort_values()

# Q8: Night repeat rate (2+ night orders since launch)
cust_night_cnt = night_del.groupby("customer_id")["order_id"].nunique()
q8_repeat_rate = (cust_night_cnt >= 2).mean() * 100

# Q9: Refund rate (refunded GMV as % of delivered GMV since launch)
night_ref_gmv = abs(sl_ref[sl_ref["is_night"]]["gmv"].sum())
day_ref_gmv = abs(sl_ref[~sl_ref["is_night"]]["gmv"].sum())
q9_night_refund = night_ref_gmv / night_del["gmv"].sum() * 100
q9_day_refund = day_ref_gmv / day_del["gmv"].sum() * 100

# Q12: Experiment (night orders per assigned user)
exp_users = exp.groupby("experiment_group")["customer_id"].nunique()
exp_night_orders = night_del.groupby("experiment_group")["order_id"].nunique()
fd_rate = exp_night_orders.get("free_delivery", 0) / exp_users["free_delivery"]
ctrl_rate = exp_night_orders.get("control", 0) / exp_users["control"]
lift_pct = (fd_rate - ctrl_rate) / ctrl_rate * 100

print("\n=== ALL 12 BUSINESS QUESTION ANSWERS ===")
print(f"Q1. Delivered orders (all 16 weeks): {q1_delivered_16w:,}")
print(f"Q2. Net GMV by city since launch (ranked):\n{net_gmv_city.apply(lambda x: f'₹{x:,.2f}').to_string()}")
print(f"Q3. Night share of orders since launch: {q3_night_share:.2f}% ({len(night_del):,} / {len(sl_del):,})")
print(f"Q4. AOV since launch -> Night: ₹{q4_night_aov:,.2f} | Day: ₹{q4_day_aov:,.2f}")
print(f"Q5. On-time % since launch -> Night: {q5_night_ontime:.2f}% | Day: {q5_day_ontime:.2f}%")
print(f"Q6. Contribution Margin / Order -> Night: ₹{night_cm_per_order:,.2f} | Day: ₹{day_cm_per_order:,.2f}")
print(f"Q7. Night CM/order by city:\n{city_cm_series.apply(lambda x: f'₹{x:,.2f}').to_string()}")
print(f"Q8. Night repeat rate (2+ orders): {q8_repeat_rate:.2f}%")
print(f"Q9. Refund rate -> Night: {q9_night_refund:.2f}% | Day: {q9_day_refund:.2f}%")
print(f"Q10. Duplicate order rows removed: {dup_removed:,}")
print(f"Q11. Raw rows stamped in UTC (legacy_pos): {utc_raw_count:,}")
print(f"Q12. Night orders/assigned user -> free_delivery: {fd_rate:.4f} | control: {ctrl_rate:.4f} | lift: +{lift_pct:.2f}%")

# M4 Statistical Significance (Welch's t-test on user-level night orders)
user_orders = night_del.groupby("customer_id")["order_id"].nunique().rename("night_orders")
exp_merged = exp.merge(user_orders, on="customer_id", how="left").fillna({"night_orders": 0})
fd_vals = exp_merged[exp_merged["experiment_group"] == "free_delivery"]["night_orders"]
ctrl_vals = exp_merged[exp_merged["experiment_group"] == "control"]["night_orders"]
t_stat, p_val = stats.ttest_ind(fd_vals, ctrl_vals, equal_var=False)
diff = fd_vals.mean() - ctrl_vals.mean()
se = np.sqrt(fd_vals.var()/len(fd_vals) + ctrl_vals.var()/len(ctrl_vals))
ci_low, ci_high = diff - 1.96*se, diff + 1.96*se
print(f"\n=== M4 EXPERIMENT SIGNIFICANCE ===")
print(f"Diff: {diff:+.4f} orders/user | 95% CI: [{ci_low:+.4f}, {ci_high:+.4f}] | t={t_stat:.2f}, p={p_val:.4e}")
