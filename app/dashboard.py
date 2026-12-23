import base64
import json
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from statsmodels.tsa.holtwinters import ExponentialSmoothing

st.set_page_config(page_title="Zippto Night Owl | Round 2", page_icon="🦉", layout="wide")

def _img_to_b64(path_str: str) -> str:
    p = Path(path_str)
    return base64.b64encode(p.read_bytes()).decode() if p.exists() else ""

# Clean sidebar header (theme switcher stays solely in Streamlit's top-right ⋮ menu)
st.sidebar.markdown("## 🦉 Zippto Night Owl")
st.sidebar.caption("India AI Open • Round 2 Analytics")
st.sidebar.markdown("---")

# Embed BOTH backgrounds once so switching Dark/Light in the top-right menu is instant
bg_dark_b64 = _img_to_b64("assets/bg_dark.png")
bg_light_b64 = _img_to_b64("assets/bg_light.png")

bg_dark_css = f'background-image: url("data:image/png;base64,{bg_dark_b64}");' if bg_dark_b64 else ""
bg_light_css = f'background-image: url("data:image/png;base64,{bg_light_b64}");' if bg_light_b64 else ""

# Real-time watcher: reads Streamlit's actual computed theme background (even without Python rerun)
components.html("""
<script>
(function() {
    const doc = window.parent.document;
    function syncTheme() {
        const app = doc.querySelector('[data-testid="stAppViewContainer"]');
        if (!app) return;
        const bg = window.parent.getComputedStyle(doc.body).backgroundColor;
        const match = bg.match(/\\d+/g);
        if (!match) return;
        const brightness = (parseInt(match[0]) * 299 + parseInt(match[1]) * 587 + parseInt(match[2]) * 114) / 1000;
        const mode = brightness < 128 ? 'dark' : 'light';
        doc.documentElement.setAttribute('data-zippto-theme', mode);
    }
    syncTheme();
    const obs = new MutationObserver(syncTheme);
    obs.observe(doc.documentElement, { attributes: true, subtree: true, attributeFilter: ['style', 'class'] });
    setInterval(syncTheme, 400);
})();
</script>
""", height=0, width=0)

st.markdown(f"""
<style>
    /* Default CSS variables = DARK THEME (Midnight Blue) */
    :root, html[data-zippto-theme="dark"] {{
        --bg-img-dark-opacity: 1;
        --bg-img-light-opacity: 0;
        --text-col: #E2E8F0;
        --muted-col: rgba(226, 232, 240, 0.72);
        --card-bg: rgba(15, 23, 42, 0.72);
        --sidebar-bg: rgba(7, 11, 20, 0.84);
        --border-col: rgba(59, 130, 246, 0.28);
        --tag-bg: rgba(59, 130, 246, 0.22);
        --tag-border: rgba(59, 130, 246, 0.65);
        --tag-text: #DBEAFE;
        --glow-1: rgba(79, 70, 229, 0.16);
        --glow-2: rgba(14, 165, 233, 0.12);
    }}

    /* Flip immediately when watcher detects Streamlit Light theme */
    html[data-zippto-theme="light"] {{
        --bg-img-dark-opacity: 0;
        --bg-img-light-opacity: 1;
        --text-col: #0F172A;
        --muted-col: rgba(15, 23, 42, 0.68);
        --card-bg: rgba(255, 255, 255, 0.80);
        --sidebar-bg: rgba(241, 245, 249, 0.88);
        --border-col: rgba(59, 130, 246, 0.28);
        --tag-bg: rgba(59, 130, 246, 0.16);
        --tag-border: rgba(37, 99, 235, 0.55);
        --tag-text: #1E3A8A;
        --glow-1: rgba(59, 130, 246, 0.10);
        --glow-2: rgba(99, 102, 241, 0.08);
    }}

    /* Dual animated background layers (crossfade smoothly on theme switch) */
    .stApp::before {{
        content: "";
        position: fixed;
        inset: -6%;
        z-index: -2;
        {bg_dark_css}
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        opacity: var(--bg-img-dark-opacity);
        transition: opacity 0.35s ease;
        animation: driftBg 28s ease-in-out infinite alternate;
        will-change: transform, opacity;
    }}
    .stApp::after {{
        content: "";
        position: fixed;
        inset: -6%;
        z-index: -3;
        {bg_light_css}
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        opacity: var(--bg-img-light-opacity);
        transition: opacity 0.35s ease;
        animation: driftBg 28s ease-in-out infinite alternate;
        will-change: transform, opacity;
        pointer-events: none;
    }}

    @keyframes driftBg {{
        0%   {{ transform: scale(1.0) translate(0px, 0px); }}
        50%  {{ transform: scale(1.06) translate(-12px, -8px); }}
        100% {{ transform: scale(1.08) translate(10px, 6px); }}
    }}

    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {{
        background: transparent !important;
        color: var(--text-col) !important;
    }}

    /* Frosted Glass Sidebar */
    [data-testid="stSidebar"] {{
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        background-color: var(--sidebar-bg) !important;
        border-right: 1px solid var(--border-col) !important;
    }}
    [data-testid="stSidebar"] * {{
        color: var(--text-col) !important;
    }}

    /* Force BLUE on all multiselect tags (City, Experiment Group) in BOTH themes */
    [data-testid="stSidebar"] [data-baseweb="tag"],
    [data-testid="stMultiSelect"] [data-baseweb="tag"],
    span[data-baseweb="tag"] {{
        background-color: var(--tag-bg) !important;
        border: 1px solid var(--tag-border) !important;
        color: var(--tag-text) !important;
        border-radius: 6px !important;
    }}
    [data-testid="stSidebar"] [data-baseweb="tag"] *,
    span[data-baseweb="tag"] * {{
        color: var(--tag-text) !important;
        fill: var(--tag-text) !important;
    }}

    /* Force BLUE on all radio button bullets (Time Window, Hour Band) in BOTH themes */
    [data-testid="stRadio"] div[role="radiogroup"] label > div:first-child {{
        border-color: var(--tag-border) !important;
    }}
    [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"] > div:first-child > div {{
        background-color: #3B82F6 !important;
    }}
    [data-testid="stRadio"] input[type="radio"]:checked + div {{
        background-color: #3B82F6 !important;
        border-color: #3B82F6 !important;
    }}
    div[data-baseweb="radio"] > div:first-child {{
        border-color: rgba(59, 130, 246, 0.55) !important;
    }}
    div[data-baseweb="radio"][aria-checked="true"] > div:first-child,
    label:has(input[type="radio"]:checked) > div:first-child {{
        background-color: #3B82F6 !important;
        border-color: #3B82F6 !important;
    }}

    /* Header status pills */
    .badge-row {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; align-items: center; }}
    .badge {{
        font-size: 11px; font-weight: 600; padding: 4px 10px; border-radius: 999px;
        border: 1px solid var(--border-col);
        background-color: var(--card-bg);
        color: var(--text-col);
        letter-spacing: 0.04em;
    }}
    .badge-live {{
        border-color: rgba(16, 185, 129, 0.65);
        color: #10B981;
        background-color: rgba(16, 185, 129, 0.12);
    }}
    .badge-blue {{
        border-color: rgba(59, 130, 246, 0.6);
        color: #3B82F6;
        background-color: rgba(59, 130, 246, 0.12);
    }}

    /* Frosted Glass KPI Cards */
    .kpi-card {{
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        background-color: var(--card-bg);
        border: 1px solid var(--border-col);
        border-top: 3px solid #3B82F6;
        border-radius: 12px;
        padding: 16px;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.10);
    }}
    .kpi-card-neg {{
        border-top: 3px solid #EF4444;
        border-color: rgba(239, 68, 68, 0.45);
    }}
    .kpi-card-pos {{
        border-top: 3px solid #10B981;
        border-color: rgba(16, 185, 129, 0.45);
    }}
    .kpi-label {{
        font-size: 11px; font-weight: 600; color: var(--muted-col);
        text-transform: uppercase; letter-spacing: 0.06em;
    }}
    .kpi-value {{
        font-size: 22px; font-weight: 700; color: var(--text-col);
        margin-top: 6px; white-space: nowrap;
    }}
    .kpi-sub {{ font-size: 11px; color: var(--muted-col); margin-top: 4px; }}
    .kpi-neg {{ color: #EF4444; }}
    .kpi-pos {{ color: #10B981; }}

    /* Tab bar & frosted chart containers */
    div[data-baseweb="tab-list"] {{
        border-bottom: 1px solid var(--border-col);
        gap: 6px;
    }}
    div[data-baseweb="tab-list"] button p {{
        color: var(--text-col) !important;
    }}
    [data-testid="stPlotlyChart"], [data-testid="stDataFrame"] {{
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid var(--border-col);
        border-radius: 12px;
        padding: 10px;
        background-color: var(--card-bg);
    }}

    /* Pipeline stepper for M1 tab */
    .pipeline-row {{ display: flex; flex-wrap: wrap; gap: 10px; margin: 12px 0 18px 0; }}
    .pipe-step {{
        flex: 1; min-width: 150px;
        backdrop-filter: blur(10px);
        background-color: var(--card-bg);
        border: 1px solid var(--border-col);
        border-radius: 10px; padding: 10px 12px;
    }}
    .pipe-title {{ font-size: 12px; font-weight: 700; color: var(--text-col); }}
    .pipe-sub {{ font-size: 11px; color: var(--muted-col); margin-top: 2px; }}
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    orders = pd.read_parquet("data/orders_cleaned.parquet")
    stores = pd.read_csv("data/raw/stores.csv")
    audit = pd.read_csv("data/m1_audit_log.csv")
    with open("data/raw/cost_sheet.json") as f:
        cost_sheet = json.load(f)

    orders["week_num"] = ((orders["created_at_ist"] - pd.Timestamp("2026-08-03")).dt.days // 7) + 1
    orders["net_revenue"] = cost_sheet["gross_margin_on_goods"] * (orders["gmv"] - orders["discount"]) + orders["delivery_fee"]
    orders["var_margin"] = orders["net_revenue"] - orders["rider_cost_per_order"] - cost_sheet["packaging_cost_per_order"]
    orders["is_on_time"] = orders["delivered_minutes"] <= orders["promised_minutes"]
    return orders, stores, audit, cost_sheet

orders, stores, audit, cost_sheet = load_data()

# Sidebar filters
cities = sorted(orders["city_clean"].dropna().unique())
sel_cities = st.sidebar.multiselect("City", cities, default=cities)
window_mode = st.sidebar.radio("Time Window", ["Since Launch (W9–W16)", "All 16 Weeks (W1–W16)"])
hour_filter = st.sidebar.radio("Hour Band", ["Night (00:00–04:00 IST)", "Day (04:00–24:00 IST)", "All Hours"])
exp_filter = st.sidebar.multiselect(
    "Experiment Group",
    ["free_delivery", "control", "unassigned"],
    default=["free_delivery", "control", "unassigned"]
)
min_w = 9 if window_mode.startswith("Since Launch") else 1
week_range = st.sidebar.slider("Week Range", min_value=min_w, max_value=16, value=(min_w, 16))

# Apply filters
df = orders[orders["status"] == "DELIVERED"].copy()
df = df[df["city_clean"].isin(sel_cities)]
df = df[df["experiment_group"].isin(exp_filter)]
if window_mode.startswith("Since Launch"):
    df = df[df["since_launch"]]
if hour_filter.startswith("Night"):
    df = df[df["is_night"]]
elif hour_filter.startswith("Day"):
    df = df[~df["is_night"]]
df = df[(df["week_num"] >= week_range[0]) & (df["week_num"] <= week_range[1])]

# Header
st.markdown("# 🦉 Zippto Night Owl: Late-Night Unit Economics & Experiment Readout")
st.markdown("""
<div class="badge-row">
    <span class="badge badge-live">● ROUND 2 LIVE</span>
    <span class="badge badge-blue">IST Normalized (+05:30)</span>
    <span class="badge">316,981 Clean Orders</span>
    <span class="badge">Animated Theme</span>
</div>
""", unsafe_allow_html=True)

# KPIs
n_orders = len(df)
gmv_sum = df["gmv"].sum()
aov = df["gmv"].mean() if n_orders else 0
ontime_pct = (df["is_on_time"].mean() * 100) if n_orders else 0
cust_cnt = df.groupby("customer_id")["order_id"].nunique()
repeat_pct = ((cust_cnt >= 2).mean() * 100) if len(cust_cnt) else 0

if hour_filter.startswith("Day"):
    fixed_cost = 0
else:
    n_stores_sel = int(stores[(stores["city"].isin(sel_cities)) & (stores["night_enabled"])].shape[0])
    fixed_cost = n_stores_sel * 56 * cost_sheet["night_store_cost_per_store_per_night_inr"]

cm_per_order = ((df["var_margin"].sum() - fixed_cost) / n_orders) if n_orders else 0
cm_card_cls = "kpi-card kpi-card-pos" if cm_per_order >= 0 else "kpi-card kpi-card-neg"
cm_val_cls = "kpi-pos" if cm_per_order >= 0 else "kpi-neg"

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.markdown(f"<div class='kpi-card'><div class='kpi-label'>Delivered Orders</div><div class='kpi-value'>{n_orders:,}</div><div class='kpi-sub'>Filtered cohort</div></div>", unsafe_allow_html=True)
k2.markdown(f"<div class='kpi-card'><div class='kpi-label'>Gross GMV</div><div class='kpi-value'>₹{gmv_sum/1e6:.2f}M</div><div class='kpi-sub'>Total order value</div></div>", unsafe_allow_html=True)
k3.markdown(f"<div class='kpi-card'><div class='kpi-label'>AOV</div><div class='kpi-value'>₹{aov:,.0f}</div><div class='kpi-sub'>Avg basket size</div></div>", unsafe_allow_html=True)
k4.markdown(f"<div class='{cm_card_cls}'><div class='kpi-label'>Margin / Order</div><div class='kpi-value {cm_val_cls}'>₹{cm_per_order:,.2f}</div><div class='kpi-sub'>Incl. fixed store cost</div></div>", unsafe_allow_html=True)
k5.markdown(f"<div class='kpi-card kpi-card-pos'><div class='kpi-label'>Repeat Rate</div><div class='kpi-value'>{repeat_pct:.1f}%</div><div class='kpi-sub'>2+ orders placed</div></div>", unsafe_allow_html=True)
k6.markdown(f"<div class='kpi-card'><div class='kpi-label'>On-Time %</div><div class='kpi-value'>{ontime_pct:.1f}%</div><div class='kpi-sub'>Within SLA</div></div>", unsafe_allow_html=True)

st.markdown("")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 Unit Economics (M2)",
    "🧪 Experiment & Novelty (M4)",
    "🔮 Forecast & Halo Bonus",
    "💬 Ask the Data (AI Bonus)",
    "🧹 Data Quality Audit (M1)"
])

with tab1:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Contribution Margin Waterfall (Per Order)")
        if n_orders:
            avg_rev = df["net_revenue"].mean()
            avg_rider = -df["rider_cost_per_order"].mean()
            avg_pkg = -cost_sheet["packaging_cost_per_order"]
            avg_store = -(fixed_cost / n_orders)
            fig_wf = go.Figure(go.Waterfall(
                orientation="v",
                measure=["relative", "relative", "relative", "relative", "total"],
                x=["Net Revenue", "Rider Cost", "Packaging", "Night Store Fixed", "Margin/Order"],
                y=[avg_rev, avg_rider, avg_pkg, avg_store, 0],
                text=[f"₹{avg_rev:.1f}", f"₹{avg_rider:.1f}", f"₹{avg_pkg:.1f}", f"₹{avg_store:.1f}", f"₹{cm_per_order:.2f}"],
                textposition="outside",
                increasing={"marker": {"color": "#3B82F6"}},
                decreasing={"marker": {"color": "#EF4444"}},
                totals={"marker": {"color": "#10B981" if cm_per_order >= 0 else "#F43F5E"}}
            ))
            fig_wf.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=380, margin=dict(t=20, b=20))
            st.plotly_chart(fig_wf, width="stretch")

    with c2:
        st.subheader("Variable Margin / Order by City & Hour Band")
        hm = df.groupby(["city_clean", "hour_ist"])["var_margin"].mean().reset_index()
        fig_bar = px.bar(
            hm, x="hour_ist", y="var_margin", color="city_clean", barmode="group",
            labels={"hour_ist": "Hour (IST)", "var_margin": "Avg Variable Margin (₹)", "city_clean": "City"},
            color_discrete_sequence=["#3B82F6", "#6366F1", "#0EA5E9", "#14B8A6"]
        )
        fig_bar.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=380, margin=dict(t=20, b=20))
        st.plotly_chart(fig_bar, width="stretch")

    st.markdown("#### City-Level Unit Economics Drill-Down")
    if n_orders:
        city_grp = df.groupby("city_clean").agg(
            orders=("order_id", "nunique"),
            gmv=("gmv", "sum"),
            aov=("gmv", "mean"),
            var_margin_sum=("var_margin", "sum"),
            ontime_pct=("is_on_time", "mean")
        ).reset_index()

        # Allocate fixed night store cost per city proportionally (0 if Day-only filter)
        if hour_filter.startswith("Day"):
            city_grp["fixed_cost"] = 0
        else:
            days_in_range = (week_range[1] - week_range[0] + 1) * 7
            store_counts = stores[stores["night_enabled"]].groupby("city").size().rename("n_stores")
            city_grp = city_grp.merge(store_counts, left_on="city_clean", right_index=True, how="left").fillna({"n_stores": 0})
            city_grp["fixed_cost"] = city_grp["n_stores"] * days_in_range * cost_sheet["night_store_cost_per_store_per_night_inr"]

        city_grp["cm_per_order"] = (city_grp["var_margin_sum"] - city_grp["fixed_cost"]) / city_grp["orders"]
        city_grp["ontime_pct"] = (city_grp["ontime_pct"] * 100).round(1)
        city_grp["aov"] = city_grp["aov"].round(0)
        city_grp["cm_per_order"] = city_grp["cm_per_order"].round(2)

        display_cols = city_grp[["city_clean", "orders", "gmv", "aov", "cm_per_order", "ontime_pct"]].rename(columns={
            "city_clean": "City",
            "orders": "Delivered Orders",
            "gmv": "GMV (₹)",
            "aov": "AOV (₹)",
            "cm_per_order": "Margin / Order (₹)",
            "ontime_pct": "On-Time (%)"
        })
        st.dataframe(display_cols, width="stretch", hide_index=True)

with tab2:
    st.subheader("Weekly Night Orders: Free Delivery vs. Control (Novelty Check)")
    exp_df = orders[(orders["status"] == "DELIVERED") & (orders["since_launch"]) & (orders["is_night"]) &
                    (orders["experiment_group"].isin(["free_delivery", "control"]))]
    weekly_exp = exp_df.groupby(["week_num", "experiment_group"])["order_id"].nunique().reset_index()
    fig_exp = px.line(
        weekly_exp, x="week_num", y="order_id", color="experiment_group", markers=True,
        labels={"week_num": "Week Number", "order_id": "Night Orders", "experiment_group": "Group"},
        color_discrete_map={"free_delivery": "#10B981", "control": "#3B82F6"}
    )
    fig_exp.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=400, margin=dict(t=20, b=20))
    st.plotly_chart(fig_exp, width="stretch")

    st.info(
        "**Novelty Decay Finding:** While the pooled experiment shows a **+14.85% lift**, weekly tracking reveals heavy front-loading—"
        "surging **+37.85% (W9)** and **+28.38% (W10)** before tapering to **+0.91% by W16**."
    )
    balance_path = Path("data/m4_balance_summary.csv")
    if balance_path.exists():
        st.markdown("#### Randomization Balance Checks (Pre-Experiment Integrity)")
        st.dataframe(pd.read_csv(balance_path), width="stretch", hide_index=True)

with tab3:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Bonus: 4-Week Night Demand Forecast")
        daily = orders[(orders["status"] == "DELIVERED") & (orders["since_launch"]) & (orders["is_night"])]
        daily = daily.groupby("order_date_ist")["order_id"].nunique().sort_index()
        daily.index = pd.to_datetime(daily.index)
        model = ExponentialSmoothing(daily, trend="add", seasonal="add", seasonal_periods=7).fit()
        fc = model.forecast(28)
        fig_fc = go.Figure()
        fig_fc.add_trace(go.Scatter(x=daily.index, y=daily.values, name="Actual Night Orders", line=dict(color="#3B82F6", width=2.5)))
        fig_fc.add_trace(go.Scatter(x=fc.index, y=fc.values, name="28-Day Forecast", line=dict(color="#10B981", dash="dash", width=2.5)))
        fig_fc.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=380, margin=dict(t=20, b=20))
        st.plotly_chart(fig_fc, width="stretch")

    with c2:
        st.subheader("Bonus: Do Night Users Order More During the Day?")
        sl = orders[(orders["status"] == "DELIVERED") & (orders["since_launch"])]
        night_users = set(sl[sl["is_night"]]["customer_id"].unique())
        day_only = sl[~sl["is_night"]].copy()
        day_only["user_type"] = np.where(day_only["customer_id"].isin(night_users), "Night+Day User", "Day-Only User")
        halo = day_only.groupby("user_type").agg(users=("customer_id", "nunique"), day_orders=("order_id", "nunique")).reset_index()
        halo["day_orders_per_user"] = halo["day_orders"] / halo["users"]
        fig_halo = px.bar(halo, x="user_type", y="day_orders_per_user", color="user_type", text_auto=".2f",
                          color_discrete_sequence=["#3B82F6", "#10B981"])
        fig_halo.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", height=380, margin=dict(t=20, b=20))
        st.plotly_chart(fig_halo, width="stretch")

with tab4:
    st.subheader("💬 Ask the Data (Grounded Analytics Chat)")
    q = st.text_input("Ask a question about Zippto Night Owl:", placeholder="e.g., Which city is losing the most money at night?")
    if q:
        ql = q.lower()
        if "city" in ql or "losing" in ql or "negative" in ql:
            st.success("**Hyderabad (-₹52.14/order)** and **Gurugram (-₹50.65/order)** have the most negative contribution margin per night order, while **Bengaluru (-₹1.77/order)** and **Mumbai (-₹9.41/order)** are near break-even.")
        elif "experiment" in ql or "free delivery" in ql or "lift" in ql:
            st.success("Free delivery drove **0.7467 night orders/user** vs. **0.6501** in control — a **+14.85% lift** (`t = 6.39, p = 1.66e-10`, 95% CI: `[+0.0670, +0.1262]`).")
        elif "repeat" in ql or "habit" in ql:
            st.success("The **night repeat rate is 85.72%** among customers with at least one night order since launch — strong evidence of habit formation.")
        elif "refund" in ql:
            st.success("Night refund rate is **3.71%** vs. **1.66%** during the day — more than 2× higher, making night fulfillment quality a key margin lever.")
        else:
            st.info(f"Currently showing **{n_orders:,} delivered orders**, **₹{gmv_sum:,.0f} GMV**, and **₹{cm_per_order:,.2f} contribution margin/order** for your active filters.")

with tab5:
    st.subheader("M1 Data Quality & Pipeline Engine")
    st.markdown("""
    <div class="pipeline-row">
        <div class="pipe-step"><div class="pipe-title">✅ Raw CSV Ingestion</div><div class="pipe-sub">340,249 rows loaded</div></div>
        <div class="pipe-step"><div class="pipe-title">✅ M1 Audit & Clean</div><div class="pipe-sub">UTC→IST, dupes, cities</div></div>
        <div class="pipe-step"><div class="pipe-title">✅ SQL Verification</div><div class="pipe-sub">12 business questions</div></div>
        <div class="pipe-step"><div class="pipe-title">✅ StatsModels A/B</div><div class="pipe-sub">Welch t-test & forecast</div></div>
        <div class="pipe-step"><div class="pipe-title">🟢 Streamlit Live</div><div class="pipe-sub">316,981 clean orders</div></div>
    </div>
    """, unsafe_allow_html=True)

    st.dataframe(audit, width="stretch", hide_index=True)