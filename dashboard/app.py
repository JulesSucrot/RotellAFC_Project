import sys
import os

# Allow imports from project root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
import plotly.express as px
from sqlalchemy import text
from db.database import engine

st.set_page_config(
    page_title="RotellAFC Dashboard",
    page_icon="🍗",
    layout="wide",
)

st.title("🍗 RotellAFC — Data Dashboard")


# ── Data loading ──────────────────────────────────────────────────────────────

@st.cache_data
def load_sales():
    return pd.read_sql("SELECT * FROM sales", engine, parse_dates=["sale_date"])


def load_feedback():
    query = """
        SELECT
            fr.id,
            fr.username,
            fr.feedback_date,
            fr.campaign_id,
            fr.comment,
            fp.sentiment,
            fp.score,
            fp.topic
        FROM feedback_raw fr
        LEFT JOIN feedback_processed fp ON fr.id = fp.id
    """
    return pd.read_sql(query, engine, parse_dates=["feedback_date"])


sales_df = load_sales()
feedback_df = load_feedback()

# ── Tabs ──────────────────────────────────────────────────────────────────────

tab_sales, tab_feedback = st.tabs(["📊 Sales Dashboard", "💬 Feedback & NLP"])


# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — SALES
# ══════════════════════════════════════════════════════════════════════════════

with tab_sales:
    st.sidebar.header("Sales Filters")

    all_countries = sorted(sales_df["country"].unique())
    selected_countries = st.sidebar.multiselect("Countries", all_countries, default=all_countries)

    all_products = sorted(sales_df["product"].unique())
    selected_products = st.sidebar.multiselect("Products", all_products, default=all_products)

    min_date = sales_df["sale_date"].min()
    max_date = sales_df["sale_date"].max()
    date_range = st.sidebar.date_input("Date range", [min_date, max_date], min_value=min_date, max_value=max_date)

    filtered = sales_df[
        sales_df["country"].isin(selected_countries)
        & sales_df["product"].isin(selected_products)
        & (sales_df["sale_date"] >= pd.Timestamp(date_range[0]))
        & (sales_df["sale_date"] <= pd.Timestamp(date_range[1]))
    ]

    # KPIs
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("💰 Total Revenue", f"${filtered['total_amount'].sum():,.0f}")
    col2.metric("🛒 Transactions", f"{len(filtered):,}")
    col3.metric("🧾 Avg Order", f"${filtered['total_amount'].mean():,.1f}")
    top_country = filtered.groupby("country")["total_amount"].sum().idxmax() if not filtered.empty else "—"
    col4.metric("🌍 Top Country", top_country)

    st.divider()

    # Map
    country_rev = filtered.groupby("country")["total_amount"].sum().reset_index()
    country_rev.columns = ["country", "revenue"]
    fig_map = px.choropleth(
        country_rev,
        locations="country",
        locationmode="country names",
        color="revenue",
        color_continuous_scale="Oranges",
        title="Revenue by Country",
    )
    fig_map.update_layout(margin={"r": 0, "t": 40, "l": 0, "b": 0})
    st.plotly_chart(fig_map, use_container_width=True)

    col_ts, col_prod = st.columns(2)

    with col_ts:
        monthly = filtered.copy()
        monthly["month"] = monthly["sale_date"].dt.to_period("M").dt.to_timestamp()
        monthly_rev = monthly.groupby("month")["total_amount"].sum().reset_index()
        fig_ts = px.line(
            monthly_rev,
            x="month",
            y="total_amount",
            title="Monthly Revenue",
            labels={"month": "Month", "total_amount": "Revenue ($)"},
            markers=True,
        )
        st.plotly_chart(fig_ts, use_container_width=True)

    with col_prod:
        prod_rev = filtered.groupby("product")["total_amount"].sum().reset_index()
        fig_prod = px.bar(
            prod_rev.sort_values("total_amount", ascending=True),
            x="total_amount",
            y="product",
            orientation="h",
            title="Revenue by Product",
            labels={"total_amount": "Revenue ($)", "product": "Product"},
            color="total_amount",
            color_continuous_scale="Oranges",
        )
        st.plotly_chart(fig_prod, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — FEEDBACK & NLP
# ══════════════════════════════════════════════════════════════════════════════

with tab_feedback:
    col_title, col_btn = st.columns([5, 1])
    with col_btn:
        if st.button("🔄 Rafraîchir"):
            feedback_df = load_feedback()

    processed = feedback_df.dropna(subset=["sentiment"])

    if processed.empty:
        st.warning("Aucune donnée NLP disponible. Lancez d'abord `python main.py`.")
    else:
        # KPIs
        counts = processed["sentiment"].value_counts()
        total = len(processed)

        col1, col2, col3 = st.columns(3)
        col1.metric("✅ Positive", f"{counts.get('POSITIVE', 0)} ({counts.get('POSITIVE', 0)/total*100:.0f}%)")
        col2.metric("❌ Negative", f"{counts.get('NEGATIVE', 0)} ({counts.get('NEGATIVE', 0)/total*100:.0f}%)")
        col3.metric("➖ Neutral", f"{counts.get('NEUTRAL', 0)} ({counts.get('NEUTRAL', 0)/total*100:.0f}%)")

        st.divider()

        col_pie, col_topic = st.columns(2)

        with col_pie:
            fig_pie = px.pie(
                values=counts.values,
                names=counts.index,
                title="Sentiment Distribution",
                color=counts.index,
                color_discrete_map={
                    "POSITIVE": "#4CAF50",
                    "NEGATIVE": "#F44336",
                    "NEUTRAL": "#FF9800",
                },
            )
            st.plotly_chart(fig_pie, use_container_width=True)

        with col_topic:
            topic_counts = processed["topic"].value_counts().reset_index()
            topic_counts.columns = ["topic", "count"]
            fig_topic = px.bar(
                topic_counts,
                x="topic",
                y="count",
                title="Comments by Topic",
                labels={"topic": "Topic", "count": "Count"},
                color="count",
                color_continuous_scale="Blues",
            )
            st.plotly_chart(fig_topic, use_container_width=True)

        # Campaign performance
        st.subheader("📈 Campaign Performance")
        camp_sentiment = processed.groupby("campaign_id").apply(
            lambda g: (g["sentiment"] == "POSITIVE").sum() / len(g) * 100
        ).reset_index()
        camp_sentiment.columns = ["campaign_id", "positive_pct"]
        camp_sentiment = camp_sentiment.sort_values("positive_pct", ascending=False).head(15)

        fig_camp = px.bar(
            camp_sentiment,
            x="campaign_id",
            y="positive_pct",
            title="Top 15 Campaigns by % Positive Sentiment",
            labels={"campaign_id": "Campaign", "positive_pct": "% Positive"},
            color="positive_pct",
            color_continuous_scale="RdYlGn",
        )
        st.plotly_chart(fig_camp, use_container_width=True)

        # Top comments
        col_pos, col_neg = st.columns(2)

        with col_pos:
            st.subheader("👍 Top Praises")
            top_pos = (
                processed[processed["sentiment"] == "POSITIVE"]
                .sort_values("score", ascending=False)[["comment", "campaign_id", "score"]]
                .head(5)
                .reset_index(drop=True)
            )
            st.dataframe(top_pos, use_container_width=True)

        with col_neg:
            st.subheader("👎 Top Complaints")
            top_neg = (
                processed[processed["sentiment"] == "NEGATIVE"]
                .sort_values("score", ascending=False)[["comment", "campaign_id", "score"]]
                .head(5)
                .reset_index(drop=True)
            )
            st.dataframe(top_neg, use_container_width=True)

        # Latest comments
        st.divider()
        st.subheader("🕐 Latest Comments")
        latest = (
            processed
            .sort_values("feedback_date", ascending=False)[
                ["feedback_date", "username", "campaign_id", "comment", "sentiment", "score", "topic"]
            ]
            .head(20)
            .reset_index(drop=True)
        )
        st.dataframe(latest, use_container_width=True)
