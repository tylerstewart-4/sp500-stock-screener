import streamlit as st
import pandas as pd
from data_sources.yahoo_finance import get_company_data
from calculations.valuation_metrics import calculate_all_metrics

st.set_page_config(
    page_title="S&P 500 Stock Screener",
    page_icon="📈",
    layout="wide"
)

st.title("📈 S&P 500 Stock Screener")

sp500 = pd.read_csv("data/sp500_tickers.csv")
sp500 = sp500.head(3)

st.subheader("S&P 500 Companies")

st.write(f"Number of companies: {len(sp500)}")

st.dataframe(sp500, use_container_width=True)

st.subheader("Valuation Analysis")

results = []

for ticker in sp500["Ticker"]:
    company_data = get_company_data(ticker)

    # TEMPORARY: Show raw Yahoo Finance data
    st.write(f"Raw data for {ticker}:")
    st.write(company_data)

    metrics = calculate_all_metrics(company_data)
    results.append(metrics)
   

valuation_df = pd.DataFrame(results)

st.dataframe(valuation_df, use_container_width=True)
