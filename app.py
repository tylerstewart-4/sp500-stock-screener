import streamlit as st
import pandas as pd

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
