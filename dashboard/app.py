import os
import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import create_engine

# =====================================
# PAGE CONFIG
# =====================================

st.set_page_config(
    page_title="AirPulse Dashboard",
    page_icon="🌍",
    layout="wide"
)

st.title("🌍 AirPulse Dashboard")
st.markdown("Automated Air Quality Monitoring & Analytics Platform")

# =====================================
# DATABASE CONFIG
# =====================================

DB_USER = os.getenv("POSTGRES_USER")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD")
DB_HOST = os.getenv("POSTGRES_HOST")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB")

# Validate env vars
required_vars = {
    "POSTGRES_USER": DB_USER,
    "POSTGRES_PASSWORD": DB_PASSWORD,
    "POSTGRES_HOST": DB_HOST,
    "POSTGRES_DB": DB_NAME,
}

missing = [k for k, v in required_vars.items() if not v]

if missing:
    st.error(
        f"Missing environment variables: {', '.join(missing)}"
    )
    st.stop()

# =====================================
# DATABASE CONNECTION
# =====================================

@st.cache_resource
def get_engine():

    connection_string = (
        f"postgresql+psycopg2://"
        f"{DB_USER}:{DB_PASSWORD}"
        f"@{DB_HOST}:{DB_PORT}"
        f"/{DB_NAME}"
    )

    return create_engine(connection_string)

try:
    engine = get_engine()
except Exception as e:
    st.error(f"Database connection failed: {e}")
    st.stop()

# =====================================
# LOAD DATA
# =====================================

@st.cache_data(ttl=300)
def load_data():

    query = """
    SELECT
        city,
        parameter,
        measurement_date,
        avg_value,
        max_value,
        min_value,
        observations
    FROM daily_pollution_summary
    """

    return pd.read_sql(query, engine)

try:
    df = load_data()

except Exception as e:
    st.error(f"Failed to load data: {e}")
    st.stop()

# =====================================
# KPI SECTION
# =====================================

st.subheader("📊 Key Metrics")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Cities Covered",
        df["city"].nunique()
    )

with col2:
    st.metric(
        "Pollutants",
        df["parameter"].nunique()
    )

with col3:
    st.metric(
        "Measurements",
        f"{df['observations'].sum():,.0f}"
    )

with col4:
    st.metric(
        "Latest Date",
        str(df["measurement_date"].max())
    )

st.divider()

# =====================================
# FILTERS
# =====================================

st.sidebar.header("Filters")

selected_city = st.sidebar.multiselect(
    "Select City",
    sorted(df["city"].unique()),
    default=sorted(df["city"].unique())
)

selected_pollutant = st.sidebar.multiselect(
    "Select Pollutant",
    sorted(df["parameter"].unique()),
    default=sorted(df["parameter"].unique())
)

filtered_df = df[
    (df["city"].isin(selected_city))
    &
    (df["parameter"].isin(selected_pollutant))
]

# =====================================
# TOP POLLUTED CITIES
# =====================================

st.subheader("🏭 Most Polluted Cities")

city_summary = (
    filtered_df
    .groupby("city", as_index=False)["avg_value"]
    .mean()
    .sort_values("avg_value", ascending=False)
)

fig_city = px.bar(
    city_summary.head(15),
    x="city",
    y="avg_value",
    title="Average Pollution by City"
)

st.plotly_chart(
    fig_city,
    use_container_width=True
)

# =====================================
# POLLUTION TRENDS
# =====================================

st.subheader("📈 Pollution Trends")

trend_df = (
    filtered_df
    .groupby(
        ["measurement_date", "parameter"],
        as_index=False
    )["avg_value"]
    .mean()
)

fig_trend = px.line(
    trend_df,
    x="measurement_date",
    y="avg_value",
    color="parameter",
    markers=True,
    title="Pollution Trends Over Time"
)

st.plotly_chart(
    fig_trend,
    use_container_width=True
)

# =====================================
# CITY COMPARISON
# =====================================

st.subheader("🌆 City Comparison")

comparison_df = (
    filtered_df
    .groupby(
        ["city", "parameter"],
        as_index=False
    )["avg_value"]
    .mean()
)

fig_compare = px.bar(
    comparison_df,
    x="city",
    y="avg_value",
    color="parameter",
    barmode="group",
    title="City vs Pollutant Comparison"
)

st.plotly_chart(
    fig_compare,
    use_container_width=True
)

# =====================================
# DATA EXPLORER
# =====================================

st.subheader("🗄️ Data Explorer")

st.dataframe(
    filtered_df.sort_values(
        "measurement_date",
        ascending=False
    ),
    use_container_width=True
)

# =====================================
# DOWNLOAD
# =====================================

csv = filtered_df.to_csv(index=False)

st.download_button(
    label="📥 Download Filtered Data",
    data=csv,
    file_name="airpulse_data.csv",
    mime="text/csv"
)