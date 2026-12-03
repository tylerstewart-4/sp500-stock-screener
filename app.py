
import streamlit as st
import pandas as pd

from data_sources.yahoo_finance import get_company_data
from calculations.valuation_metrics import calculate_all_metrics
from screening.strategy_builder import screen_companies


st.set_page_config(
    page_title="S&P 500 Stock Screener",
    page_icon="📈",
    layout="wide"
)

st.title("📈 S&P 500 Quantitative Value Screener")

# Load S&P 500 companies
sp500 = pd.read_csv("data/sp500_tickers.csv")

# TEMPORARY: Only test the first 3 companies
sp500 = sp500.head(500)

st.subheader("S&P 500 Companies")

st.write(f"Number of companies: {len(sp500)}")

st.dataframe(sp500, use_container_width=True)



if st.button("Retrieve Financial Data"):

    with st.spinner("Retrieving company financial data..."):

        company_results = []

        progress_bar = st.progress(0)
        status_text = st.empty()

        total_companies = len(sp500)

        for i, ticker in enumerate(sp500["Ticker"], start=1):

            status_text.write(
                f"Retrieving {ticker} ({i} of {total_companies})..."
            )

            company_data = get_company_data(ticker)
            metrics = calculate_all_metrics(company_data)

            company_results.append(metrics)

            progress_bar.progress(i / total_companies)

        financial_df = pd.DataFrame(company_results)

        st.session_state["financial_df"] = financial_df

        status_text.success(
            f"Completed! Retrieved data for {total_companies} companies."
        )


# Display financial metrics
if "financial_df" in st.session_state:

    st.subheader("Valuation Metrics")

    st.dataframe(
        st.session_state["financial_df"],
        use_container_width=True
    )


    # Strategy Builder
    st.subheader("Build Your Screening Strategy")

    st.write("Choose your own minimum valuation requirements.")

    col1, col2, col3 = st.columns(3)

    with col1:
        use_ebit = st.checkbox(
            "Use EBIT Enterprise Yield",
            value=True
        )

        ebit_threshold = st.number_input(
            "Minimum EBIT Yield (%)",
            min_value=-100.0,
            max_value=100.0,
            value=4.0,
            step=0.5
        )

    with col2:
        use_gross_profit = st.checkbox(
            "Use Gross Profits Yield",
            value=True
        )

        gross_threshold = st.number_input(
            "Minimum Gross Profits Yield (%)",
            min_value=-100.0,
            max_value=100.0,
            value=5.0,
            step=0.5
        )

    with col3:
        use_fcf = st.checkbox(
            "Use FCF Yield",
            value=True
        )

        fcf_threshold = st.number_input(
            "Minimum FCF Yield (%)",
            min_value=-100.0,
            max_value=100.0,
            value=2.5,
            step=0.5
        )


    thresholds = {}

    if use_ebit:
        thresholds["EBIT Enterprise Yield (%)"] = ebit_threshold

    if use_gross_profit:
        thresholds["Gross Profits Yield (%)"] = gross_threshold

    if use_fcf:
        thresholds["FCF Yield (%)"] = fcf_threshold


    rule_choice = st.radio(
        "Screening rule",
        ["Pass All", "Pass Minimum"]
    )

    minimum_passes = None

    if rule_choice == "Pass Minimum" and thresholds:

        minimum_passes = st.number_input(
            "Minimum number of metrics to pass",
            min_value=1,
            max_value=len(thresholds),
            value=1
        )


    if st.button("Run Screening Strategy"):

        screening_results = screen_companies(
            st.session_state["financial_df"].to_dict("records"),
            thresholds,
            rule="all" if rule_choice == "Pass All" else "minimum",
            minimum_passes=minimum_passes
        )

        st.session_state["screening_results"] = screening_results


    # Display screening results
    if "screening_results" in st.session_state:

        st.subheader("Screening Results")

        st.dataframe(
            st.session_state["screening_results"],
            use_container_width=True
        )

