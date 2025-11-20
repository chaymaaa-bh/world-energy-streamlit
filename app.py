import os
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px

# -------------------------------------------------
# PAGE CONFIG
# -------------------------------------------------
st.set_page_config(
    page_title="World Energy Intelligence",
    page_icon="⚡",
    layout="wide",
)

# -------------------------------------------------
# CUSTOM LIGHT THEME CSS
# -------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;500;600&display=swap');

    * {
        font-family: 'Poppins', sans-serif !important;
    }

    .stApp {
        background: radial-gradient(circle at top left, #f9fafb 0, #e0f7ff 35%, #f0fff4 100%);
        color: #111827;
    }

    .hero {
        border-radius: 18px;
        padding: 20px 25px;
        margin-bottom: 22px;
        background: linear-gradient(135deg, #e0f7fa, #f0fff4);
        box-shadow: 0 10px 28px rgba(0,0,0,0.10);
    }

    .hero-title {
        font-size: 1.9rem;
        font-weight: 600;
        color: #065f46;
        margin-bottom: 0.15rem;
    }

    .hero-subtitle {
        font-size: 0.95rem;
        color: #374151;
    }

    .card {
        background: #ffffff;
        border-radius: 16px;
        padding: 16px 18px;
        border: 1px solid #e5e7eb;
        box-shadow: 0 6px 16px rgba(0,0,0,0.04);
    }

    .kpi-card {
        background: #ffffff;
        border-radius: 14px;
        padding: 12px 14px;
        border: 1px solid #d1fae5;
        box-shadow: 0 6px 16px rgba(16, 185, 129, 0.12);
    }

    .kpi-label {
        font-size: 0.75rem;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #6b7280;
    }

    .kpi-value {
        font-size: 1.35rem;
        font-weight: 600;
        color: #065f46;
    }

    .kpi-note {
        font-size: 0.72rem;
        color: #374151;
    }

    div[data-baseweb="tab-list"] {
        gap: 0.5rem;
    }

    button[role="tab"] {
        border-radius: 999px !important;
        padding: 8px 22px !important;
        font-size: 0.9rem !important;
        color: #374151 !important;
        background: #ffffff !important;
        border: 1px solid #d1d5db !important;
    }

    button[role="tab"][aria-selected="true"] {
        background: linear-gradient(135deg, #bbf7d0, #e0f2fe) !important;
        color: #065f46 !important;
        border-color: #6ee7b7 !important;
    }

    section[data-testid="stSidebar"] {
        background: #f9fafb;
        border-right: 1px solid #e5e7eb;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# -------------------------------------------------
# LOAD DATA
# -------------------------------------------------
DATA_FILE = "World Energy Consumption.csv"

@st.cache_data
def load_data(path):
    if not os.path.exists(path):
        return None

    df = pd.read_csv(path)

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df["year"] = pd.to_numeric(df["year"], errors="coerce")

    df["co2_per_capita"] = np.where(
        df["greenhouse_gas_emissions"].notna() & df["population"].notna(),
        (df["greenhouse_gas_emissions"] * 1_000_000) / df["population"],
        np.nan,
    )

    df["low_carbon_consumption"] = df["renewables_consumption"] + df["nuclear_consumption"]

    BAD = [
        "Ember", "OECD", "Asia", "Africa", "Europe",
        "America", "World", "Union", "income",
        "Coal", "Gas", "Oil", "Power", "Hydro"
    ]
    df = df[df["country"].apply(lambda x: isinstance(x, str) and not any(b in x for b in BAD))]

    df = df.dropna(subset=["year"])
    df["year"] = df["year"].astype(int)

    return df

df = load_data(DATA_FILE)

if df is None or df.empty:
    st.error("Dataset not found or empty.")
    st.stop()

# -------------------------------------------------
# SIDEBAR FILTERS
# -------------------------------------------------
years = sorted(df["year"].unique())
min_year, max_year = min(years), max(years)

st.sidebar.markdown("### 📅 Year Range")
year_range = st.sidebar.slider(
    "Choose years",
    min_value=min_year,
    max_value=max_year,
    value=(2000, max_year),
)

df_filtered = df[(df["year"] >= year_range[0]) & (df["year"] <= year_range[1])]

if df_filtered.empty:
    st.warning("No data for this year range.")
    st.stop()

# -------------------------------------------------
# HEADER
# -------------------------------------------------
st.markdown(
    """
    <div class="hero">
        <div class="hero-title">World Energy Intelligence ⚡</div>
        <p class="hero-subtitle">A clean analytical dashboard exploring global energy use, emissions, and renewable transition.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# -------------------------------------------------
# NAVIGATION TABS
# -------------------------------------------------
tab_overview, tab_country, tab_trends, tab_compare, tab_emissions = st.tabs(
    ["🌍 Overview", "🏳 Country Explorer", "📈 Global Trends", "⚖️ Compare Countries", "☁ Emissions & Renewables"]
)

# ---------------- WORLD DATA HELPER ----------------
def world_data(df_in):
    return df_in.groupby("year", as_index=False).agg(
        primary_energy=("primary_energy_consumption", "sum"),
        ghg=("greenhouse_gas_emissions", "sum"),
        renewables_share=("renewables_share_energy", "mean"),
        low_carbon_share=("low_carbon_share_energy", "mean"),
        per_capita=("energy_per_capita", "mean"),
    )

world = world_data(df_filtered)

# -------------------------------------------------
# TAB 1 — OVERVIEW
# -------------------------------------------------
with tab_overview:

    latest = world.iloc[-1]

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown("<div class='kpi-card'><div class='kpi-label'>Primary Energy</div>"
                    f"<div class='kpi-value'>{latest.primary_energy:,.0f}</div>"
                    "<div class='kpi-note'>TWh</div></div>", unsafe_allow_html=True)
    with c2:
        st.markdown("<div class='kpi-card'><div class='kpi-label'>GHG Emissions</div>"
                    f"<div class='kpi-value'>{latest.ghg:,.0f}</div>"
                    "<div class='kpi-note'>Mt CO₂-eq</div></div>", unsafe_allow_html=True)
    with c3:
        st.markdown("<div class='kpi-card'><div class='kpi-label'>Renewables Share</div>"
                    f"<div class='kpi-value'>{latest.renewables_share:.1f}%</div>"
                    "<div class='kpi-note'>of energy mix</div></div>", unsafe_allow_html=True)
    with c4:
        st.markdown("<div class='kpi-card'><div class='kpi-label'>Countries</div>"
                    f"<div class='kpi-value'>{df_filtered.country.nunique()}</div>"
                    "<div class='kpi-note'>represented</div></div>", unsafe_allow_html=True)

    st.markdown("### 📈 Global primary energy consumption")
    fig = px.area(
        world,
        x="year", y="primary_energy",
        template="simple_white",
    )
    fig.update_traces(line_color="#16a34a")
    st.plotly_chart(fig, use_container_width=True)

# -------------------------------------------------
# TAB 2 — COUNTRY EXPLORER
# -------------------------------------------------
with tab_country:

    st.subheader("Country Profile")
    countries = sorted(df_filtered["country"].unique())
    country = st.selectbox("Select a country", countries)

    dc = df_filtered[df_filtered["country"] == country]

    col1, col2 = st.columns(2)
    with col1:
        fig = px.line(dc, x="year", y="primary_energy_consumption",
                      title="Primary Energy (TWh)", markers=True,
                      template="simple_white")
        fig.update_traces(line_color="#14b8a6")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig2 = px.line(dc, x="year", y="co2_per_capita",
                       title="CO₂ per Capita (t/person)", markers=True,
                       template="simple_white")
        fig2.update_traces(line_color="#f97316")
        st.plotly_chart(fig2, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        fig3 = px.line(dc, x="year", y="renewables_share_energy",
                       title="Renewables Share (%)", template="simple_white")
        fig3.update_traces(line_color="#22c55e")
        st.plotly_chart(fig3, use_container_width=True)

    with col4:
        mix = dc[["year", "coal_consumption", "oil_consumption", "gas_consumption", "low_carbon_consumption"]]
        mix = mix.melt(id_vars="year", var_name="source", value_name="value")

        fig4 = px.bar(mix, x="year", y="value", color="source",
                      title="Energy Mix by Source (TWh)", template="simple_white")
        st.plotly_chart(fig4, use_container_width=True)

# -------------------------------------------------
# TAB 3 — GLOBAL TRENDS
# -------------------------------------------------
with tab_trends:

    st.subheader("Global Trends")

    c1, c2 = st.columns(2)
    with c1:
        fig = px.line(world, x="year", y="ghg",
                      title="Global GHG Emissions", template="simple_white")
        fig.update_traces(line_color="#ef4444")
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        fig2 = px.line(world, x="year", y="per_capita",
                       title="Energy per Capita", template="simple_white")
        fig2.update_traces(line_color="#0ea5e9")
        st.plotly_chart(fig2, use_container_width=True)

# -------------------------------------------------
# TAB 4 — COMPARE COUNTRIES
# -------------------------------------------------
with tab_compare:

    st.subheader("Compare Countries")

    latest_year = df_filtered["year"].max()
    latest_df = df_filtered[df_filtered["year"] == latest_year]

    countries = sorted(latest_df["country"].unique())
    selected = st.multiselect("Countries", countries, default=countries[:5])

    df_sel = latest_df[latest_df["country"].isin(selected)]

    col1, col2 = st.columns(2)

    with col1:
        fig = px.bar(
            df_sel.sort_values("energy_per_capita", ascending=False),
            x="country", y="energy_per_capita",
            title="Energy per Capita", text_auto=True,
            template="simple_white",
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        df_bubble = df_sel.dropna(
            subset=["population", "primary_energy_consumption", "greenhouse_gas_emissions"]
        )

        if df_bubble.empty:
            st.info("Not enough valid data for this chart.")
        else:
            fig2 = px.scatter(
                df_bubble,
                x="primary_energy_consumption",
                y="greenhouse_gas_emissions",
                size="population",
                color="country",
                hover_name="country",
                template="simple_white",
                title="Energy vs Emissions (bubble = population)",
                labels={
                    "primary_energy_consumption": "Primary Energy (TWh)",
                    "greenhouse_gas_emissions": "GHG Emissions (Mt CO₂-eq)"
                }
            )

            fig2.update_layout(margin=dict(l=10, r=10, t=35, b=10))
            st.plotly_chart(fig2, use_container_width=True)

# -------------------------------------------------
# TAB 5 — EMISSIONS & RENEWABLES (ANIMATED)
# -------------------------------------------------
with tab_emissions:

    st.subheader("Emissions vs Renewables (Animated)")

    df_anim = df_filtered.dropna(
        subset=["population", "primary_energy_consumption", "greenhouse_gas_emissions"]
    )

    valid_years = sorted(df_anim["year"].unique())
    if not valid_years:
        st.info("No valid data available.")
        st.stop()

    first_valid_year = valid_years[0]

    st.caption(f"Animation starts from **{first_valid_year}**.")

    df_anim = df_anim[df_anim["year"] >= first_valid_year]

    fig = px.scatter(
        df_anim,
        x="primary_energy_consumption",
        y="greenhouse_gas_emissions",
        color="renewables_share_energy",
        size="population",
        hover_name="country",
        animation_frame="year",
        template="simple_white",
        labels={
            "primary_energy_consumption": "Primary energy (TWh)",
            "greenhouse_gas_emissions": "GHG emissions (Mt CO₂-eq)",
            "renewables_share_energy": "Renewables share (%)",
        },
        title=f"Energy vs Emissions — Animated from {first_valid_year}",
    )

    fig.update_layout(
        margin=dict(l=10, r=10, t=45, b=10),
        coloraxis_colorbar=dict(title="Renewables %")
    )

    st.plotly_chart(fig, use_container_width=True)
