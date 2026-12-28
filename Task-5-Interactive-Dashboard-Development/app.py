
from pathlib import Path

import pandas as pd
import streamlit as st

# =========================================================
# 1. PAGE CONFIGURATION
# =========================================================

DATA = Path(__file__).parent / "data"

st.set_page_config(
    page_title="Zephyrlink | Business Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# =========================================================
# 2. PREMIUM DASHBOARD DESIGN
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: #080F1B;
    color: #EAF1F8;
}

[data-testid="stHeader"] {
    background: #080F1B;
}

.block-container {
    max-width: 1500px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

.main-heading {
    font-size: 34px;
    font-weight: 800;
    color: #F1F6FC;
    letter-spacing: -1.2px;
    margin-bottom: 5px;
}

.sub-heading {
    color: #8EA2B9;
    font-size: 14px;
    margin-bottom: 22px;
}

.section-heading {
    font-size: 19px;
    font-weight: 700;
    color: #EAF1F8;
    margin-top: 26px;
    margin-bottom: 12px;
}

.kpi-card {
    background: linear-gradient(145deg, #14243A, #101B2D);
    border: 1px solid #263C55;
    border-radius: 15px;
    padding: 20px 18px;
    min-height: 132px;
}

.kpi-label {
    font-size: 12px;
    font-weight: 700;
    color: #91A8C0;
    letter-spacing: 0.8px;
}

.kpi-value {
    font-size: 27px;
    font-weight: 800;
    color: #F4F8FF;
    margin-top: 14px;
}

.kpi-description {
    color: #43D6B5;
    font-size: 11px;
    margin-top: 7px;
}

.info-card {
    background: #111F31;
    border: 1px solid #263C55;
    border-radius: 12px;
    padding: 16px;
    min-height: 85px;
}

.info-label {
    color: #43D6B5;
    font-size: 11px;
    font-weight: 700;
    margin-bottom: 8px;
}

.info-value {
    color: #EAF1F8;
    font-size: 16px;
    font-weight: 600;
}

.filter-label {
    color: #9DB0C5;
    font-size: 12px;
}

hr {
    border-color: #26384D;
}

[data-testid="stPlotlyChart"],
[data-testid="stVegaLiteChart"] {
    border-radius: 12px;
}

footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


# =========================================================
# 3. HELPER FUNCTIONS
# =========================================================

def inr(value):
    """Format numbers using Indian digit grouping."""
    value = int(round(value))
    number = str(value)

    if len(number) <= 3:
        return number

    last_three = number[-3:]
    remaining = number[:-3]
    groups = []

    while len(remaining) > 2:
        groups.insert(0, remaining[-2:])
        remaining = remaining[:-2]

    if remaining:
        groups.insert(0, remaining)

    return ",".join(groups + [last_three])


def month_label(month):
    return pd.Timestamp(month + "-01").strftime("%b %Y")


# =========================================================
# 4. LOAD AND JOIN DATA
# =========================================================

@st.cache_data
def load_data():

    bills = pd.read_csv(DATA / "monthly_bills.csv")

    customers = pd.read_csv(
        DATA / "customers.csv",
        parse_dates=["SignupDate", "ChurnDate"]
    )

    plans = pd.read_csv(DATA / "plans.csv")
    cities = pd.read_csv(DATA / "cities.csv")

    # Join customer information to bills
    customers = customers.merge(
        cities[["City", "Region"]],
        on="City",
        how="left",
        validate="many_to_one"
    )

    # Join plans directly to monthly bills
    bills = bills.merge(
        customers[
            ["CustomerID", "City", "Region",
             "PaymentMethod", "ChurnDate"]
        ],
        on="CustomerID",
        how="left",
        validate="many_to_one"
    )

    bills = bills.merge(
        plans[["PlanID", "PlanCategory"]],
        on="PlanID",
        how="left",
        validate="many_to_one"
    )

    # Identify customers who left during their final bill month
    bills["LeftThisMonth"] = (
        bills["ChurnDate"].dt.strftime("%Y-%m")
        == bills["BillMonth"]
    )

    return bills


bills = load_data()

months = sorted(
    bills["BillMonth"].dropna().unique().tolist()
)


# =========================================================
# 5. DASHBOARD HEADER
# =========================================================

st.markdown(
    '<div class="main-heading">ZEPHYRLINK FIBRE</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-heading">'
    'BUSINESS INTELLIGENCE &nbsp; | &nbsp; '
    'CUSTOMER ANALYTICS &nbsp; | &nbsp; REVENUE PERFORMANCE'
    '</div>',
    unsafe_allow_html=True
)

st.markdown(
    "**Workora Data Analytics Internship – Task 5** "
    "| Prepared by Akshaya M"
)

st.divider()


# =========================================================
# 6. INTERACTIVE FILTERS
# =========================================================

st.markdown(
    '<div class="section-heading">Dashboard Filters</div>',
    unsafe_allow_html=True
)

f1, f2, f3 = st.columns([2, 1, 1])

with f1:
    start, end = st.select_slider(
        "Select date range",
        options=months,
        value=(months[0], months[-1]),
        format_func=month_label
    )

with f2:
    regions = st.multiselect(
        "Region",
        sorted(bills["Region"].dropna().unique()),
        placeholder="All regions"
    )

with f3:
    categories = st.multiselect(
        "Plan category",
        sorted(bills["PlanCategory"].dropna().unique()),
        placeholder="All categories"
    )


# =========================================================
# 7. APPLY FILTERS
# =========================================================

view = bills[
    (bills["BillMonth"] >= start)
    & (bills["BillMonth"] <= end)
].copy()

if regions:
    view = view[view["Region"].isin(regions)]

if categories:
    view = view[view["PlanCategory"].isin(categories)]

if view.empty:
    st.warning(
        "No bills match the selected filters. "
        "Please change your filter selection."
    )
    st.stop()


# =========================================================
# 8. KPI CALCULATIONS
# =========================================================

total_revenue = view["AmountINR"].sum()

# Customers billed in the final selected month
active_users = view.loc[
    view["BillMonth"] == end,
    "CustomerID"
].nunique()

# Unique customers billed in selected period
customers_billed = view["CustomerID"].nunique()

# Unique customers who left during selected months
customers_left = view.loc[
    view["LeftThisMonth"],
    "CustomerID"
].nunique()

churn_rate = (
    customers_left / customers_billed * 100
    if customers_billed > 0 else 0
)

# Each bill counts as one ticket
average_ticket = (
    total_revenue / len(view)
    if len(view) > 0 else 0
)


# =========================================================
# 9. KPI SUMMARY CARDS
# =========================================================

st.markdown(
    '<div class="section-heading">Performance Overview</div>',
    unsafe_allow_html=True
)

k1, k2, k3, k4 = st.columns(4)

kpi_data = [
    (
        k1,
        "TOTAL REVENUE",
        f"₹{inr(total_revenue)}",
        "Revenue billed in selected period"
    ),
    (
        k2,
        "ACTIVE USERS",
        inr(active_users),
        f"Customers billed in {month_label(end)}"
    ),
    (
        k3,
        "CHURN RATE",
        f"{churn_rate:.2f}%",
        f"{inr(customers_left)} customers left"
    ),
    (
        k4,
        "AVERAGE TICKET SIZE",
        f"₹{inr(average_ticket)}",
        "Average revenue per bill"
    )
]

for col, label, value, description in kpi_data:

    with col:
        st.markdown(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">{label}</div>
                <div class="kpi-value">{value}</div>
                <div class="kpi-description">{description}</div>
            </div>
            """,
            unsafe_allow_html=True
        )


# =========================================================
# 10. MONTHLY REVENUE TREND
# =========================================================

st.markdown(
    '<div class="section-heading">Revenue Performance</div>',
    unsafe_allow_html=True
)

monthly = (
    view.groupby("BillMonth", as_index=False)
    ["AmountINR"].sum()
)

monthly["Month"] = pd.to_datetime(
    monthly["BillMonth"] + "-01"
)

monthly = monthly.set_index("Month")

st.markdown("#### Monthly Revenue Trend (₹)")

st.area_chart(
    monthly[["AmountINR"]],
    color="#43D6B5",
    height=330,
    use_container_width=True
)


# =========================================================
# 11. REVENUE BY REGION
# =========================================================

st.markdown(
    '<div class="section-heading">Regional Performance</div>',
    unsafe_allow_html=True
)

left, right = st.columns(2)

with left:

    st.markdown("#### Revenue by Region (₹)")

    region_revenue = (
        view.groupby("Region")["AmountINR"]
        .sum()
        .sort_values(ascending=False)
    )

    st.bar_chart(
        region_revenue,
        color="#43D6B5",
        height=320,
        use_container_width=True
    )


# =========================================================
# 12. CHURN BY PLAN CATEGORY
# =========================================================

with right:

    st.markdown("#### Customer Churn by Plan Category (%)")

    category_churn = (
        view.groupby("PlanCategory")
        .agg(
            customers=("CustomerID", "nunique"),
            leavers=(
                "CustomerID",
                lambda s: s[view.loc[s.index, "LeftThisMonth"]].nunique()
            )
        )
    )

    category_churn["Churn %"] = (
        category_churn["leavers"]
        / category_churn["customers"].replace(0, pd.NA)
        * 100
    ).fillna(0)

    category_churn = category_churn.sort_values(
        "Churn %",
        ascending=False
    )

    st.bar_chart(
        category_churn[["Churn %"]],
        color="#F29B72",
        height=320,
        use_container_width=True
    )


# =========================================================
# 13. TOP 10 CITIES BY REVENUE
# =========================================================

st.markdown(
    '<div class="section-heading">Geographical Performance</div>',
    unsafe_allow_html=True
)

st.markdown("#### Top 10 Cities by Revenue (₹)")

city_revenue = (
    view.groupby("City")["AmountINR"]
    .sum()
    .sort_values(ascending=False)
    .head(10)
)

st.bar_chart(
    city_revenue,
    color="#78AFFF",
    height=350,
    horizontal=True,
    use_container_width=True
)


# =========================================================
# 14. BUSINESS INSIGHTS
# =========================================================

st.markdown(
    '<div class="section-heading">Business Insights</div>',
    unsafe_allow_html=True
)

region_totals = (
    view.groupby("Region")["AmountINR"].sum()
)

category_totals = (
    view.groupby("PlanCategory")["AmountINR"].sum()
)

best_region = region_totals.idxmax()
best_category = category_totals.idxmax()

best_city = city_revenue.index[0]

insight_columns = st.columns(3)

insights = [
    (
        insight_columns[0],
        "HIGHEST REVENUE REGION",
        best_region
    ),
    (
        insight_columns[1],
        "TOP PERFORMING PLAN",
        best_category
    ),
    (
        insight_columns[2],
        "LEADING CITY",
        best_city
    )
]

for col, heading, value in insights:

    with col:
        st.markdown(
            f"""
            <div class="info-card">
                <div class="info-label">{heading}</div>
                <div class="info-value">{value}</div>
            </div>
            """,
            unsafe_allow_html=True
        )


# =========================================================
# 15. DATA LIMITATIONS AND FOOTER
# =========================================================

st.divider()

st.markdown("#### About this dashboard")

st.caption(
    "Revenue represents the amount billed, not cash received. "
    "Active Users counts customers billed in the final selected month, "
    "including customers who left during that month. "
    "All Zephyrlink Fibre data is fictional practice data."
)

st.caption(
    "Zephyrlink Fibre | Workora Data Analytics Internship – Task 5 "
    "| Interactive Business Intelligence Dashboard"
)
