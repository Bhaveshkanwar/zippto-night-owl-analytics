
import streamlit as st
import pandas as pd
import plotly.express as px

# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🌙",
    layout="wide"
)

DATA = "public_data/"


# =====================================================
# 2. LOAD AGGREGATED PUBLIC DATA
# =====================================================

@st.cache_data
def load_data():

    aov = pd.read_csv(DATA + "aov_analysis.csv")
    city_gmv = pd.read_csv(DATA + "city_net_gmv.csv")
    city_cm = pd.read_csv(DATA + "city_night_contribution_margin.csv")
    cm = pd.read_csv(DATA + "contribution_margin_summary.csv")
    experiment = pd.read_csv(DATA + "experiment_analysis.csv")
    ontime = pd.read_csv(DATA + "ontime_analysis.csv")
    refunds = pd.read_csv(DATA + "refund_analysis_linked.csv")
    repeat = pd.read_csv(DATA + "repeat_summary.csv")

    return (
        aov,
        city_gmv,
        city_cm,
        cm,
        experiment,
        ontime,
        refunds,
        repeat
    )


(
    aov,
    city_gmv,
    city_cm,
    cm,
    experiment,
    ontime,
    refunds,
    repeat
) = load_data()


# =====================================================
# 3. SIDEBAR - METHODOLOGY & BUSINESS RULES
# =====================================================

st.sidebar.title("🌙 Dashboard Controls")

st.sidebar.divider()

st.sidebar.markdown(
    "### 📌 Analysis Methodology & Business Rules"
)

st.sidebar.markdown(
    """
    **1. Analysis Period**
    - Analysis starts from 28 September 2026.
    - All timestamps are standardized to Indian Standard Time (IST).
    - Analysis covers the available 16-week dataset.

    **2. Night Order Definition**
    - Night orders: 00:00–03:59 IST.
    - Day orders: 04:00 IST onwards.
    - 04:00 AM orders are included in Day.

    **3. Order Scope & Data Cleaning**
    - Delivered orders are used for order performance metrics.
    - Test orders are excluded.
    - Duplicate records are removed.
    - City spelling variations are standardized.
    - Refunds are treated separately and linked to original orders.

    **4. Net GMV**
    - Net GMV = Delivered GMV − Refunded GMV.
    - City-wise Net GMV is calculated since launch.

    **5. Average Order Value (AOV)**
    - AOV = Total Delivered GMV / Delivered Orders.
    - Day and Night AOV are calculated separately.

    **6. On-Time Delivery**
    - An order is on time when:
      Actual Delivery Time ≤ Promised Delivery Time.
    - On-Time % = On-Time Orders / Delivered Orders × 100.

    **7. Contribution Margin**
    - Net Revenue = 22% × (GMV − Discount) + Delivery Fee.
    - Rider cost is based on the order hour.
    - Packaging cost = ₹7 per order.
    - Night store cost = ₹2,300 per night-enabled store per night.
    - Night store costs include nights with zero orders.
    - Contribution Margin = Net Revenue − Rider Cost − Packaging Cost − Night Store Cost.
    - CM per Order = Total Contribution Margin / Delivered Orders.

    **8. Refund Rate**
    - Refund Rate = Refunded GMV / Delivered GMV × 100.
    - Refunds are classified using the original order's Day/Night period.

    **9. Night Repeat Rate**
    - Repeat customers are customers with at least 2 Night orders.
    - Repeat Rate = Repeat Night Customers / Unique Night Customers × 100.

    **10. Free Delivery Experiment**
    - Night orders per assigned user are compared between Control and Free Delivery groups.
    - Observed Lift = (Treatment Average − Control Average) / Control Average × 100.
    - Statistical significance and incremental offer costs must be evaluated separately.
    """
)

st.sidebar.divider()

st.sidebar.info(
    "🔒 Public dashboard uses aggregated business data. "
    "Individual customer and order identifiers are not displayed."
)


# =====================================================
# 4. HEADER
# =====================================================

st.title("🌙 Zippto Night Owl Analytics")

st.caption(
    "Are late-night orders making or losing money?"
)

st.caption(
    "Business Performance | Financial Analysis | Customer Insights"
)


# =====================================================
# 5. EXECUTIVE SUMMARY
# =====================================================

st.divider()

st.header("📊 Executive Summary")

day_orders = int(
    aov.loc[aov["period"] == "Day", "total_orders"].iloc[0]
)

night_orders = int(
    aov.loc[aov["period"] == "Night", "total_orders"].iloc[0]
)

total_orders = day_orders + night_orders

night_share = (
    night_orders / total_orders * 100
)

day_cm = cm.loc[
    cm["period"] == "Day",
    "cm_per_order"
].iloc[0]

night_cm = cm.loc[
    cm["period"] == "Night",
    "cm_per_order"
].iloc[0]

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Delivered Orders",
    f"{total_orders:,}"
)

c2.metric(
    "Night Order Share",
    f"{night_share:.2f}%"
)

c3.metric(
    "Day CM / Order",
    f"₹{day_cm:.2f}"
)

c4.metric(
    "Night CM / Order",
    f"₹{night_cm:.2f}"
)


# =====================================================
# 6. DAY VS NIGHT PERFORMANCE
# =====================================================

st.divider()

st.header("☀️ Day vs 🌙 Night Performance")

left, right = st.columns(2)

with left:

    fig = px.bar(
        aov,
        x="period",
        y="average_order_value",
        color="period",
        text="average_order_value",
        title="Average Order Value"
    )

    fig.update_traces(
        texttemplate="₹%{y:.2f}",
        textposition="outside"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


with right:

    fig = px.bar(
        ontime,
        x="period",
        y="on_time_percentage",
        color="period",
        text="on_time_percentage",
        title="On-Time Delivery Percentage"
    )

    fig.update_traces(
        texttemplate="%{y:.2f}%",
        textposition="outside"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


st.subheader("Performance Summary")

performance_summary = aov.merge(
    ontime,
    on=["period", "total_orders"]
)

st.dataframe(
    performance_summary,
    use_container_width=True,
    hide_index=True
)


# =====================================================
# 7. CITY-WISE NET GMV
# =====================================================

st.divider()

st.header("🏙️ City-wise Net GMV")

fig = px.bar(
    city_gmv,
    x="city",
    y="net_gmv",
    color="city",
    text="net_gmv",
    title="Net GMV by City Since Launch"
)

fig.update_traces(
    texttemplate="₹%{y:,.0f}",
    textposition="outside"
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.dataframe(
    city_gmv,
    use_container_width=True,
    hide_index=True
)


# =====================================================
# 8. CONTRIBUTION MARGIN ANALYSIS
# =====================================================

st.divider()

st.header("💰 Contribution Margin Analysis")

fig = px.bar(
    cm,
    x="period",
    y="cm_per_order",
    color="period",
    text="cm_per_order",
    title="Contribution Margin per Order: Day vs Night"
)

fig.update_traces(
    texttemplate="₹%{y:.2f}",
    textposition="outside"
)

fig.add_hline(
    y=0,
    line_dash="dash",
    annotation_text="Break-even"
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.subheader("Financial Cost Breakdown")

st.dataframe(
    cm,
    use_container_width=True,
    hide_index=True
)


# =====================================================
# 9. CITY-WISE NIGHT PROFITABILITY
# =====================================================

st.divider()

st.header("🌃 City-wise Night Profitability")

fig = px.bar(
    city_cm,
    x="city",
    y="cm_per_night_order",
    color="city",
    text="cm_per_night_order",
    title="Night Contribution Margin per Order by City"
)

fig.update_traces(
    texttemplate="₹%{y:.2f}",
    textposition="outside"
)

fig.add_hline(
    y=0,
    line_dash="dash",
    annotation_text="Break-even"
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.dataframe(
    city_cm,
    use_container_width=True,
    hide_index=True
)


# =====================================================
# 10. REFUND ANALYSIS
# =====================================================

st.divider()

st.header("↩️ Refund Analysis")

fig = px.bar(
    refunds,
    x="period",
    y="refund_rate_percentage",
    color="period",
    text="refund_rate_percentage",
    title="Refund Rate: Day vs Night"
)

fig.update_traces(
    texttemplate="%{y:.2f}%",
    textposition="outside"
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.dataframe(
    refunds,
    use_container_width=True,
    hide_index=True
)


# =====================================================
# 11. NIGHT CUSTOMER REPEAT ANALYSIS
# =====================================================

st.divider()

st.header("🔁 Night Customer Repeat Analysis")

repeat_rate = float(
    repeat["repeat_rate"].iloc[0]
)

unique_customers = int(
    repeat["unique_night_customers"].iloc[0]
)

repeat_customers = int(
    repeat["repeat_night_customers"].iloc[0]
)

one_time_customers = (
    unique_customers - repeat_customers
)

c1, c2, c3 = st.columns(3)

c1.metric(
    "Unique Night Customers",
    f"{unique_customers:,}"
)

c2.metric(
    "Repeat Night Customers",
    f"{repeat_customers:,}"
)

c3.metric(
    "Night Repeat Rate",
    f"{repeat_rate:.2f}%"
)

repeat_distribution = pd.DataFrame({
    "Customer Type": [
        "Repeat Customers",
        "One-time Customers"
    ],
    "Customers": [
        repeat_customers,
        one_time_customers
    ]
})

fig = px.pie(
    repeat_distribution,
    names="Customer Type",
    values="Customers",
    hole=0.55,
    title="Night Customer Repeat Distribution"
)

st.plotly_chart(
    fig,
    use_container_width=True
)


# =====================================================
# 12. FREE DELIVERY EXPERIMENT
# =====================================================

st.divider()

st.header("🧪 Free Delivery Experiment")

experiment = experiment.copy()

experiment["avg_night_orders_per_user"] = (
    experiment["total_night_orders"]
    / experiment["assigned_users"]
)

rates = experiment.set_index(
    "experiment_group"
)["avg_night_orders_per_user"]

control = rates["control"]

treatment = rates["free_delivery"]

lift = (
    (treatment - control) / control * 100
    if control != 0 else 0
)

c1, c2, c3 = st.columns(3)

c1.metric(
    "Control Average",
    f"{control:.4f}"
)

c2.metric(
    "Free Delivery Average",
    f"{treatment:.4f}"
)

c3.metric(
    "Observed Order Lift",
    f"{lift:+.2f}%"
)

fig = px.bar(
    experiment,
    x="experiment_group",
    y="avg_night_orders_per_user",
    color="experiment_group",
    text="avg_night_orders_per_user",
    title="Average Night Orders per Assigned User"
)

fig.update_traces(
    texttemplate="%{y:.4f}",
    textposition="outside"
)

st.plotly_chart(
    fig,
    use_container_width=True
)

st.dataframe(
    experiment,
    use_container_width=True,
    hide_index=True
)

st.info(
    "The observed lift is not proof of statistical significance "
    "or improved profitability. Further statistical testing "
    "and offer-cost analysis are required."
)


# =====================================================
# 13. BUSINESS INSIGHTS & RECOMMENDATIONS
# =====================================================

st.divider()

st.header("💡 Business Insights & Recommendations")

st.markdown(
    """
    **1. Night operations need profitability improvement**

    Night contribution margin is negative at ₹22.78 per order,
    compared with positive Day contribution margin of ₹97.17.

    **2. Investigate city-level economics**

    Hyderabad has the most negative Night contribution margin
    per order at ₹53.96. Gurugram has the largest total
    Night contribution loss.

    **3. Night delivery reliability is higher**

    Night on-time delivery is 80.31%, compared with 66.58%
    during Day.

    **4. Review Night refunds**

    Night refund rate is 2.72%, compared with 1.81% during Day.

    **5. Evaluate free delivery carefully**

    The experiment shows higher Night orders per assigned user
    in the free-delivery group. Validate incremental costs and
    statistical significance before scaling.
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
