import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="S&P 500 Stock Screener",
    page_icon="📈",
    layout="wide"
)

st.title("📈 S&P 500 Stock Screener")

st.write("Current S&P 500 Companies")

url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"

sp500 = pd.read_html(url)[0]

st.write(f"Number of companies: {len(sp500)}")

st.dataframe(
    sp500[["Symbol", "Security", "GICS Sector"]],
    use_container_width=True
)
