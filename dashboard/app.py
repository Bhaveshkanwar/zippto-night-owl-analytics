
import streamlit as st
import pandas as pd
import plotly.express as px

# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Zippto | Night Owl Analytics",
    page_icon="🌙",
    layout="wide"
)

LAUNCH_DATE = pd.Timestamp(
    "2026-09-28",
    tz="Asia/Kolkata"
)

GROSS_MARGIN = 0.22
PACKAGING_COST = 7.0
NIGHT_STORE_COST = 2300.0


# =====================================================
# 2. LOAD AND PREPARE DATA
# =====================================================

@st.cache_data
def load_data():

    orders = pd.read_csv(
    "data/cleaned_delivered_orders_public.csv"
    )

    all_orders = pd.read_csv(
    "data/cleaned_orders_with_refunds_public.csv"
    )

    rider_costs = pd.read_csv(
        "cost_rider_by_hour.csv"
    )

    stores = pd.read_csv(
        "stores.csv"
    )

    experiment_summary = pd.read_csv(
    "data/experiment_summary_public.csv"
    )

    experiment_summary["avg_night_orders_per_user"] = (
    experiment_summary["total_night_orders"]
    / experiment_summary["assigned_users"]
    )

    # Convert timestamps into IST
    orders["created_at_ist"] = pd.to_datetime(
        orders["created_at_ist"],
        utc=True
    ).dt.tz_convert("Asia/Kolkata")

    all_orders["created_at_ist"] = pd.to_datetime(
        all_orders["created_at_ist"],
        utc=True
    ).dt.tz_convert("Asia/Kolkata")

    # Filter orders since launch
    orders = orders[
        orders["created_at_ist"] >= LAUNCH_DATE
    ].copy()

    # Numeric conversions
    numeric_columns = [
        "gmv",
        "discount",
        "delivery_fee",
        "delivered_minutes",
        "promised_minutes"
    ]

    for col in numeric_columns:
        orders[col] = pd.to_numeric(
            orders[col],
            errors="coerce"
        )

    orders[numeric_columns] = (
        orders[numeric_columns].fillna(0)
    )

    # Day and Night classification
    orders["hour"] = (
        orders["created_at_ist"].dt.hour
    )

    orders["period"] = orders["hour"].apply(
        lambda h: "Night" if 0 <= h < 4 else "Day"
    )

    # Rider cost
    orders = orders.merge(
        rider_costs,
        on="hour",
        how="left"
    )

    if orders["rider_cost_per_order"].isna().any():
        raise ValueError(
            "Some orders do not have a matching rider cost."
        )

    # Net revenue
    orders["net_revenue"] = (
        (orders["gmv"] - orders["discount"])
        * GROSS_MARGIN
        + orders["delivery_fee"]
    )

    # Packaging cost
    orders["packaging_cost"] = PACKAGING_COST

    # Contribution margin before store cost
    orders["base_cm"] = (
        orders["net_revenue"]
        - orders["rider_cost_per_order"]
        - orders["packaging_cost"]
    )

    # On-time delivery
    orders["is_on_time"] = (
        orders["delivered_minutes"]
        <= orders["promised_minutes"]
    )

    # Calendar nights since launch
    last_date = all_orders[
        "created_at_ist"
    ].max().date()

    calendar_nights = (
        last_date - LAUNCH_DATE.date()
    ).days + 1

    # Night-enabled stores
    night_stores = stores[
        stores["night_enabled"] == True
    ].copy()

    city_store_counts = (
        night_stores.groupby("city")
        .size()
        .to_dict()
    )

    total_night_stores = len(night_stores)

    # Prepare refunds
    refunds = all_orders[
        all_orders["status"] == "REFUNDED"
    ][["order_id", "gmv"]].copy()

    refunds["original_order_id"] = (
        refunds["order_id"]
        .str.replace(r"-R$", "", regex=True)
    )

    refunds["refunded_gmv"] = (
        pd.to_numeric(
            refunds["gmv"],
            errors="coerce"
        ).abs()
    )

    # Link refunds with original delivered orders
    linked_refunds = refunds.merge(
        orders[
            [
                "order_id",
                "city",
                "period",
                "created_at_ist"
            ]
        ],
        left_on="original_order_id",
        right_on="order_id",
        how="inner"
    )

    # Night customer repeat analysis
    night_orders = orders[
        orders["period"] == "Night"
    ]

    customer_night_counts = (
        night_orders.groupby("customer_id")
        .size()
        .reset_index(name="night_order_count")
    )

  

    return (
    orders,
    linked_refunds,
    customer_night_counts,
    experiment_summary,
    city_store_counts,
    total_night_stores,
    calendar_nights
)


(
    orders,
    linked_refunds,
    customer_night_counts,
    experiment_summary,
    city_store_counts,
    total_night_stores,
    calendar_nights
) = load_data()


# =====================================================
# 3. HELPER FUNCTIONS
# =====================================================

def money(value):
    return f"₹{value:,.2f}"


def get_cm_summary(data, selected_city="All"):

    summary = (
        data.groupby("period")
        .agg(
            total_orders=("order_id", "count"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost_per_order", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            base_cm=("base_cm", "sum")
        )
        .reset_index()
    )

    if selected_city == "All":
        store_count = total_night_stores
    else:
        store_count = city_store_counts.get(
            selected_city, 0
        )

    night_cost = (
        store_count
        * calendar_nights
        * NIGHT_STORE_COST
    )

    summary["night_store_cost"] = (
        summary["period"].apply(
            lambda p: night_cost if p == "Night" else 0
        )
    )

    summary["total_cm"] = (
        summary["base_cm"]
        - summary["night_store_cost"]
    )

    summary["cm_per_order"] = (
        summary["total_cm"]
        / summary["total_orders"]
    )

    return summary


# =====================================================
# 4. SIDEBAR FILTERS
# =====================================================

st.sidebar.title("🌙 Dashboard Controls")

period_filter = st.sidebar.selectbox(
    "Select Period",
    ["All", "Day", "Night"]
)

city_filter = st.sidebar.selectbox(
    "Select City",
    ["All"] + sorted(
        orders["city"].dropna().unique().tolist()
    )
)


st.sidebar.divider()

st.sidebar.markdown("### 📌 Analysis Methodology")

st.sidebar.markdown(
    """
    - **Night Window:** 00:00–04:00 IST
    - **Analysis Period Start:** 28 September 2026
    - **Order Scope:** Delivered orders
    - **Refund Treatment:** Linked to original orders
    - **Financial Costs:** Rider, packaging and night store costs
    """
)


# Apply filters
filtered = orders.copy()

if period_filter != "All":
    filtered = filtered[
        filtered["period"] == period_filter
    ]

if city_filter != "All":
    filtered = filtered[
        filtered["city"] == city_filter
    ]

# Link refunds to currently selected original orders
selected_order_ids = set(
    filtered["order_id"]
)

filtered_refunds = linked_refunds[
    linked_refunds["original_order_id"].isin(
        selected_order_ids
    )
].copy()


# =====================================================
# 5. HEADER AND EXECUTIVE SUMMARY
# =====================================================

st.title("🌙 Zippto Night Owl Analytics")

st.caption(
    "Are late-night orders making or losing money?"
)

st.caption(
    "Business Performance | Financial Analysis | Customer Insights"
)

st.divider()

st.header("📊 Executive Summary")

total_orders = len(filtered)

total_gmv = filtered["gmv"].sum()

aov = (
    filtered["gmv"].mean()
    if total_orders else 0
)

night_share = (
    (filtered["period"] == "Night").sum()
    / total_orders * 100
    if total_orders else 0
)

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Delivered Orders (Since Launch)",
    f"{total_orders:,}"
)

c2.metric(
    "Delivered GMV",
    f"₹{total_gmv:,.0f}"
)

c3.metric(
    "Average Order Value",
    money(aov)
)

c4.metric(
    "Night Order Share",
    f"{night_share:.2f}%"
)


# =====================================================
# 6. DAY VS NIGHT PERFORMANCE
# =====================================================

st.divider()

st.header("☀️ Day vs 🌙 Night Performance")

performance = (
    filtered.groupby("period")
    .agg(
        total_orders=("order_id", "count"),
        total_gmv=("gmv", "sum"),
        average_order_value=("gmv", "mean"),
        on_time_orders=("is_on_time", "sum")
    )
    .reset_index()
)

performance["on_time_percentage"] = (
    performance["on_time_orders"]
    / performance["total_orders"] * 100
)

left, right = st.columns(2)

with left:

    fig_orders = px.bar(
        performance,
        x="period",
        y="total_orders",
        color="period",
        text="total_orders",
        title="Delivered Orders: Day vs Night"
    )

    fig_orders.update_traces(
        texttemplate="%{y:,.0f}",
        textposition="outside"
    )

    st.plotly_chart(
        fig_orders,
        use_container_width=True
    )

with right:

    fig_aov = px.bar(
        performance,
        x="period",
        y="average_order_value",
        color="period",
        text="average_order_value",
        title="Average Order Value"
    )

    fig_aov.update_traces(
        texttemplate="₹%{y:.2f}",
        textposition="outside"
    )

    st.plotly_chart(
        fig_aov,
        use_container_width=True
    )

st.subheader("On-Time Delivery Performance")

fig_ontime = px.bar(
    performance,
    x="period",
    y="on_time_percentage",
    color="period",
    text="on_time_percentage",
    title="On-Time Delivery Percentage"
)

fig_ontime.update_traces(
    texttemplate="%{y:.2f}%",
    textposition="outside"
)

st.plotly_chart(
    fig_ontime,
    use_container_width=True
)


# =====================================================
# 7. CITY-WISE NET GMV
# =====================================================

st.divider()

st.header("🏙️ City-wise Net GMV")

city_delivered = (
    filtered.groupby("city")["gmv"]
    .sum()
    .reset_index(name="delivered_gmv")
)

city_refunds = (
    filtered_refunds.groupby("city")["refunded_gmv"]
    .sum()
    .reset_index()
)

city_net = city_delivered.merge(
    city_refunds,
    on="city",
    how="left"
)

city_net["refunded_gmv"] = (
    city_net["refunded_gmv"].fillna(0)
)

city_net["net_gmv"] = (
    city_net["delivered_gmv"]
    - city_net["refunded_gmv"]
)

city_net = city_net.sort_values(
    "net_gmv",
    ascending=False
)

fig_city = px.bar(
    city_net,
    x="city",
    y="net_gmv",
    color="city",
    text="net_gmv",
    title="Net GMV by City"
)

fig_city.update_traces(
    texttemplate="₹%{y:,.0f}",
    textposition="outside"
)

st.plotly_chart(
    fig_city,
    use_container_width=True
)

st.dataframe(
    city_net.round(2),
    use_container_width=True,
    hide_index=True
)


# =====================================================
# 8. CONTRIBUTION MARGIN ANALYSIS
# =====================================================

st.divider()

st.header("💰 Contribution Margin Analysis")

st.caption(
    "Are late-night orders actually profitable?"
)

cm_summary = get_cm_summary(
    filtered,
    city_filter
)

day_row = cm_summary[
    cm_summary["period"] == "Day"
]

night_row = cm_summary[
    cm_summary["period"] == "Night"
]

day_cm = (
    day_row["cm_per_order"].iloc[0]
    if not day_row.empty else 0
)

night_cm = (
    night_row["cm_per_order"].iloc[0]
    if not night_row.empty else 0
)

col1, col2, col3 = st.columns(3)

col1.metric(
    "Day CM / Order",
    money(day_cm) if not day_row.empty else "N/A"
)

col2.metric(
    "Night CM / Order",
    money(night_cm) if not night_row.empty else "N/A",
    delta=(
        f"{night_cm - day_cm:.2f} vs Day"
        if not day_row.empty and not night_row.empty
        else None
    ),
    delta_color="inverse"
)

col3.metric(
    "Night Total Contribution",
    money(
        night_row["total_cm"].iloc[0]
    ) if not night_row.empty else "N/A"
)

fig_cm = px.bar(
    cm_summary,
    x="period",
    y="cm_per_order",
    color="period",
    text="cm_per_order",
    title="Contribution Margin per Order"
)

fig_cm.update_traces(
    texttemplate="₹%{y:.2f}",
    textposition="outside"
)

fig_cm.add_hline(
    y=0,
    line_dash="dash",
    annotation_text="Break-even"
)

fig_cm.update_layout(
    xaxis_title="Period",
    yaxis_title="Contribution Margin (₹)"
)

st.plotly_chart(
    fig_cm,
    use_container_width=True
)

st.subheader("Financial Cost Breakdown")

st.dataframe(
    cm_summary.round(2),
    use_container_width=True,
    hide_index=True
)


# =====================================================
# 9. CITY-WISE NIGHT PROFITABILITY
# =====================================================

st.divider()

st.header("🏙️ City-wise Night Profitability")

# This analysis always shows all cities
# independent of sidebar filters.

city_night = orders[
    orders["period"] == "Night"
].copy()

city_summary = (
    city_night.groupby("city")
    .agg(
        night_orders=("order_id", "count"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        base_cm=("base_cm", "sum")
    )
    .reset_index()
)

city_summary["night_enabled_stores"] = (
    city_summary["city"]
    .map(city_store_counts)
    .fillna(0)
)

city_summary["night_store_cost"] = (
    city_summary["night_enabled_stores"]
    * calendar_nights
    * NIGHT_STORE_COST
)

city_summary["total_cm"] = (
    city_summary["base_cm"]
    - city_summary["night_store_cost"]
)

city_summary["cm_per_order"] = (
    city_summary["total_cm"]
    / city_summary["night_orders"]
)

city_summary = city_summary.sort_values(
    "cm_per_order"
)

fig_city_cm = px.bar(
    city_summary,
    x="city",
    y="cm_per_order",
    color="cm_per_order",
    text="cm_per_order",
    title="Night Contribution Margin per Order by City"
)

fig_city_cm.update_traces(
    texttemplate="₹%{y:.2f}",
    textposition="outside"
)

fig_city_cm.add_hline(
    y=0,
    line_dash="dash",
    annotation_text="Break-even"
)

st.plotly_chart(
    fig_city_cm,
    use_container_width=True
)

st.dataframe(
    city_summary.round(2),
    use_container_width=True,
    hide_index=True
)


# =====================================================
# 10. REFUND ANALYSIS
# =====================================================

st.divider()

st.header("↩️ Refund Analysis")

refund_delivered = (
    filtered.groupby("period")["gmv"]
    .sum()
    .reset_index(name="delivered_gmv")
)

refund_period = (
    filtered_refunds.groupby("period")["refunded_gmv"]
    .sum()
    .reset_index()
)

refund_summary = refund_delivered.merge(
    refund_period,
    on="period",
    how="left"
)

refund_summary["refunded_gmv"] = (
    refund_summary["refunded_gmv"].fillna(0)
)

refund_summary["refund_rate"] = (
    refund_summary["refunded_gmv"]
    / refund_summary["delivered_gmv"] * 100
)

fig_refund = px.bar(
    refund_summary,
    x="period",
    y="refund_rate",
    color="period",
    text="refund_rate",
    title="Refund Rate: Day vs Night"
)

fig_refund.update_traces(
    texttemplate="%{y:.2f}%",
    textposition="outside"
)

st.plotly_chart(
    fig_refund,
    use_container_width=True
)

st.dataframe(
    refund_summary.round(2),
    use_container_width=True,
    hide_index=True
)


# =====================================================
# 11. CUSTOMER REPEAT ANALYSIS
# =====================================================

st.divider()

st.header("👥 Night Customer Repeat Analysis")

total_night_customers = len(
    customer_night_counts
)

repeat_customers = (
    customer_night_counts["night_order_count"] >= 2
).sum()

repeat_rate = (
    repeat_customers / total_night_customers * 100
    if total_night_customers else 0
)

col1, col2, col3 = st.columns(3)

col1.metric(
    "Unique Night Customers",
    f"{total_night_customers:,}"
)

col2.metric(
    "Repeat Customers",
    f"{repeat_customers:,}"
)

col3.metric(
    "Night Repeat Rate",
    f"{repeat_rate:.2f}%"
)

repeat_chart_data = pd.DataFrame({
    "Customer Type": [
        "Repeat Customers",
        "One-time Customers"
    ],
    "Customers": [
        repeat_customers,
        total_night_customers - repeat_customers
    ]
})

fig_repeat = px.pie(
    repeat_chart_data,
    names="Customer Type",
    values="Customers",
    hole=0.55,
    title="Night Customer Repeat Distribution"
)

st.plotly_chart(
    fig_repeat,
    use_container_width=True
)


# =====================================================
# 12. FREE DELIVERY EXPERIMENT
# =====================================================

st.divider()

st.header("🧪 Free Delivery Experiment")



rates = experiment_summary.set_index(
    "experiment_group"
)["avg_night_orders_per_user"]

control_rate = rates.get("control", 0)

treatment_rate = rates.get("free_delivery", 0)

lift = (
    (treatment_rate - control_rate)
    / control_rate * 100
    if control_rate else 0
)

col1, col2, col3 = st.columns(3)

col1.metric(
    "Control Average",
    f"{control_rate:.4f}"
)

col2.metric(
    "Free Delivery Average",
    f"{treatment_rate:.4f}"
)

col3.metric(
    "Observed Order Lift",
    f"{lift:+.2f}%"
)

fig_experiment = px.bar(
    experiment_summary,
    x="experiment_group",
    y="avg_night_orders_per_user",
    color="experiment_group",
    text="avg_night_orders_per_user",
    title="Average Night Orders per Assigned User"
)

fig_experiment.update_traces(
    texttemplate="%{y:.4f}",
    textposition="outside"
)

st.plotly_chart(
    fig_experiment,
    use_container_width=True
)

st.dataframe(
    experiment_summary.round(4),
    use_container_width=True,
    hide_index=True
)

st.info(
    "The observed lift is not proof of statistical significance "
    "or improved profitability. Further statistical testing "
    "and offer-cost analysis are required."
)


# =====================================================
# 13. BUSINESS INSIGHTS AND RECOMMENDATIONS
# =====================================================

st.divider()

st.header("💡 Business Insights & Recommendations")

st.markdown(
    """
    **1. Night operations need profitability improvement**

    Night contribution margin is negative at ₹22.78 per order,
    compared with positive Day contribution margin of ₹97.17.

    **2. Prioritize Hyderabad and Gurugram**

    These cities have the most negative Night contribution
    margin per order.

    **3. Night customers show strong repeat behaviour**

    The Night repeat rate is 85.72%, indicating strong
    repeat-order behaviour among Night customers.

    **4. Review refund performance**

    Night refund rate is 2.72%, compared with 1.81% during Day.

    **5. Evaluate free delivery carefully**

    The experiment shows 14.85% higher Night orders per assigned
    user in the free-delivery group. Validate incremental costs
    and statistical significance before scaling.
    """
)


# =====================================================
# 14. FOOTER
# =====================================================

st.divider()

st.caption(
    "Zippto Night Owl | Business Performance & Profitability Dashboard"
)

st.caption(
    "Analysis Period: 28 Sep 2026 onwards | "
    "Timezone: Asia/Kolkata (IST)"
)


st.success(
    "Dashboard loaded successfully!"
)
