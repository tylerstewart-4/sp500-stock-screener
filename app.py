
import streamlit as st
import pandas as pd

from data_sources.yahoo_finance import get_company_data
from calculations.valuation_metrics import calculate_all_metrics
from screening.strategy_builder import screen_companies
from backtesting.historical_data import get_historical_prices
from backtesting.strategy_testing import select_top_companies

st.set_page_config(
    page_title="S&P 500 Stock Screener",
    page_icon="📈",
    layout="wide"
)

st.title("📈 S&P 500 Quantitative Value Screener")

# Load S&P 500 companies
sp500 = pd.read_csv("data/sp500_tickers.csv")

# TEMPORARY: Only test the first 5 companies
sp500 = sp500.head(100)

# Create application tabs
screener_tab, backtest_tab = st.tabs(
    ["Stock Screener", "Backtesting"]
)


# ==========================================
# STOCK SCREENER TAB
# ==========================================

with screener_tab:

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

    # Strategy Builder
    st.subheader("Build Your Screening Strategy")

    st.write(
        "Choose your financial metrics and set your own requirements."
    )

    # First row of metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        use_ebit = st.checkbox("Use EBIT Enterprise Yield", value=True)
        ebit_threshold = st.number_input(
            "Minimum EBIT Yield (%)",
            value=4.0,
            step=0.5
        )

    with col2:
        use_gross_profit = st.checkbox(
            "Use Gross Profits Yield", value=True
        )
        gross_threshold = st.number_input(
            "Minimum Gross Profits Yield (%)",
            value=5.0,
            step=0.5
        )

    with col3:
        use_fcf = st.checkbox("Use FCF Yield", value=True)
        fcf_threshold = st.number_input(
            "Minimum FCF Yield (%)",
            value=2.5,
            step=0.5
        )

    with col4:
        use_earnings = st.checkbox("Use Earnings Yield", value=True)
        earnings_threshold = st.number_input(
            "Minimum Earnings Yield (%)",
            value=3.0,
            step=0.5
        )

    # Second row of metrics
    col5, col6, col7, col8 = st.columns(4)

    with col5:
        use_ebitda = st.checkbox(
            "Use EBITDA Enterprise Yield", value=True
        )
        ebitda_threshold = st.number_input(
            "Minimum EBITDA Yield (%)",
            value=6.0,
            step=0.5
        )

    with col6:
        use_roe = st.checkbox("Use ROE", value=True)
        roe_threshold = st.number_input(
            "Minimum ROE (%)",
            value=15.0,
            step=1.0
        )

    with col7:
        use_debt = st.checkbox("Use Debt-to-EBITDA", value=True)
        debt_threshold = st.number_input(
            "Maximum Debt-to-EBITDA (x)",
            value=3.0,
            step=0.5
        )

    with col8:
        use_revenue = st.checkbox(
            "Use Revenue Enterprise Yield", value=True
        )
        revenue_threshold = st.number_input(
            "Minimum Revenue Yield (%)",
            value=10.0,
            step=0.5
        )

    # Build selected thresholds
    thresholds = {}

    if use_ebit:
        thresholds["EBIT Enterprise Yield (%)"] = ebit_threshold

    if use_gross_profit:
        thresholds["Gross Profits Yield (%)"] = gross_threshold

    if use_fcf:
        thresholds["FCF Yield (%)"] = fcf_threshold

    if use_earnings:
        thresholds["Earnings Yield (%)"] = earnings_threshold

    if use_ebitda:
        thresholds["EBITDA Enterprise Yield (%)"] = ebitda_threshold

    if use_roe:
        thresholds["ROE (%)"] = roe_threshold

    if use_debt:
        thresholds["Debt-to-EBITDA (x)"] = debt_threshold

    if use_revenue:
        thresholds["Revenue Enterprise Yield (%)"] = revenue_threshold

    # Screening rules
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

        if "financial_df" not in st.session_state:
            st.warning("Please retrieve financial data first.")

        elif not thresholds:
            st.warning("Please select at least one financial metric.")

        else:
            screening_results = screen_companies(
                st.session_state["financial_df"].to_dict("records"),
                thresholds,
                rule="all" if rule_choice == "Pass All" else "minimum",
                minimum_passes=minimum_passes
            )

            st.session_state["screening_results"] = screening_results

    # Display results outside the button
    if "screening_results" in st.session_state:

        st.subheader("Screening Results")

        st.dataframe(
            st.session_state["screening_results"],
            use_container_width=True
        )




# ==========================================
# BACKTESTING TAB
# ==========================================

with backtest_tab:

    st.subheader("Strategy Backtesting")

    st.write(
        "Test how your quantitative screening strategy would have "
        "performed using historical market data."
    )

    st.info(
        "Backtesting is currently under development. "
        "These settings will be used for the historical simulation."
    )

    # Portfolio Settings
    st.subheader("Portfolio Settings")

    st.write("The portfolio will select the top 10% of S&P 500 companies.")

    testing_period = st.selectbox(
        "Historical testing period",
        [1, 3, 5, 10],
        index=2,
        format_func=lambda x: f"{x} years"
    )

    rebalance_frequency = st.selectbox(
        "Rebalancing frequency",
        ["Monthly", "Quarterly", "Annually"],
        index=2
    )

    # Benchmark
    st.subheader("Benchmark")

    st.write("S&P 500 Benchmark: SPY")

    # Strategy Selection
    st.subheader("Strategy Selection")

    st.write(
        "Rank S&P 500 companies using your selected screening strategy "
        "and select the top 10%."
    )

    if st.button("Select Top 10% of Companies"):

        if "screening_results" not in st.session_state:

            st.warning(
                "Please run a screening strategy in the Stock Screener tab first."
            )

        else:

            ranked_results = select_top_companies(
                st.session_state["screening_results"],
                top_percent=10
            )

            st.session_state["ranked_results"] = ranked_results

            st.session_state["selected_companies"] = (
                ranked_results[ranked_results["Selected"]]
            )

    # Display selected companies
    if "selected_companies" in st.session_state:

        st.success(
            f"{len(st.session_state['selected_companies'])} companies selected."
        )

        st.dataframe(
            st.session_state["selected_companies"],
            use_container_width=True
        )

    # Historical Data Test
    st.subheader("Historical Data Test")

    if st.button("Download Historical Prices"):

        if "selected_companies" not in st.session_state:

            st.warning(
                "Please select the top 10% of companies first."
            )

        elif st.session_state["selected_companies"].empty:

            st.warning("No companies were selected.")

        else:

            tickers = (
                st.session_state["selected_companies"]["Ticker"]
                .dropna()
                .tolist()
            )

            with st.spinner("Downloading historical price data..."):

                historical_prices = get_historical_prices(
                    tickers,
                    years=testing_period
                )

                if historical_prices.empty:

                    st.error("No historical price data was returned.")

                else:

                    st.session_state["historical_prices"] = historical_prices

                    st.success("Historical prices downloaded successfully!")

    # Display downloaded data
    if "historical_prices" in st.session_state:

        st.subheader("Historical Price Data")

        st.dataframe(
            st.session_state["historical_prices"],
            use_container_width=True
        )

        st.write(
            "Number of trading days:",
            len(st.session_state["historical_prices"])
        )

        st.write(
            "Stocks retrieved:",
            len(st.session_state["historical_prices"].columns)
        )

    # Backtesting Results
    st.subheader("Backtesting Results")

    st.write(
        "Annual returns, strategy comparisons, and performance "
        "charts will appear here once the backtesting engine is built."
    )


