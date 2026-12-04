
import streamlit as st
import pandas as pd

from data_sources.yahoo_finance import get_company_data
from calculations.valuation_metrics import calculate_all_metrics
from screening.strategy_builder import screen_companies
from backtesting.historical_data import get_historical_prices
from backtesting.strategy_testing import (
    select_top_companies,
    calculate_portfolio_performance,
    calculate_individual_stock_performance
)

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

screener_tab, backtest_tab, comparison_tab, guide_tab = st.tabs(
    [
        "Stock Screener",
        "Backtesting",
        "Strategy Comparison",
        "Guide & Explanations"
    ]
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

        screening_results = st.session_state["screening_results"].copy()

        st.dataframe(
            screening_results,
            use_container_width=True
        )

        # ==========================================
        # BUY / HOLD / SELL CLASSIFICATION
        # ==========================================

        st.divider()

        st.subheader("Buy / Hold / Sell Analysis")

        st.write(
            "Adjust the number of metrics a company must pass "
            "to receive a BUY or HOLD classification."
        )

        selected_metric_count = len(thresholds)

        buy_col, hold_col = st.columns(2)

        with buy_col:

            buy_threshold = st.slider(
                "BUY: Minimum metrics passed",
                min_value=1,
                max_value=selected_metric_count,
                value=max(1, min(6, selected_metric_count)),
                key="stock_screener_buy_threshold"
            )

        with hold_col:

            hold_threshold = st.slider(
                "HOLD: Minimum metrics passed",
                min_value=0,
                max_value=selected_metric_count,
                value=min(3, selected_metric_count),
                key="stock_screener_hold_threshold"
            )

        if buy_threshold <= hold_threshold:

            st.warning(
                "The BUY threshold must be higher than the HOLD threshold."
            )

        else:

            # Assign classifications
            screening_results["Investment Decision"] = "SELL"

            screening_results.loc[
                screening_results["Metrics Passed"] >= hold_threshold,
                "Investment Decision"
            ] = "HOLD"

            screening_results.loc[
                screening_results["Metrics Passed"] >= buy_threshold,
                "Investment Decision"
            ] = "BUY"

            # Display classification counts
            buy_count = (
                screening_results["Investment Decision"] == "BUY"
            ).sum()

            hold_count = (
                screening_results["Investment Decision"] == "HOLD"
            ).sum()

            sell_count = (
                screening_results["Investment Decision"] == "SELL"
            ).sum()

            decision_col1, decision_col2, decision_col3 = st.columns(3)

            decision_col1.metric("BUY Candidates", buy_count)
            decision_col2.metric("HOLD Candidates", hold_count)
            decision_col3.metric("SELL Candidates", sell_count)

            # Separate company tables
            st.subheader("BUY Candidates")

            st.dataframe(
                screening_results[
                    screening_results["Investment Decision"] == "BUY"
                ],
                use_container_width=True
            )

            st.subheader("HOLD Candidates")

            st.dataframe(
                screening_results[
                    screening_results["Investment Decision"] == "HOLD"
                ],
                use_container_width=True
            )

            st.subheader("SELL Candidates")

            st.dataframe(
                screening_results[
                    screening_results["Investment Decision"] == "SELL"
                ],
                use_container_width=True
            )

            st.session_state["investment_classifications"] = screening_results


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
        "Measure how your quantitative screening strategy "
        "performed against the S&P 500 benchmark."
    )

    # Portfolio Settings
    st.subheader("Portfolio Settings")

    st.write(
        "The portfolio selects the top 10% of companies "
        "and invests equally in each selected company."
    )

    testing_period = st.selectbox(
        "Historical testing period",
        [1, 3, 5, 10],
        index=2,
        format_func=lambda x: f"{x} years"
    )

    starting_investment = st.number_input(
        "Starting Investment ($)",
        min_value=1000,
        max_value=1000000,
        value=10000,
        step=1000
    )

    st.caption(
        "Both your strategy and SPY will start with the same investment."
    )

    # Benchmark
    st.subheader("Benchmark")

    st.write("S&P 500 Benchmark: SPY")

    # Strategy Selection
    st.subheader("Strategy Selection")

    st.write(
        "Run your screening strategy first, then select the top 10% "
        "of companies to include in your portfolio."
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

            # Clear old results when selection changes
            st.session_state.pop("historical_prices", None)
            st.session_state.pop("daily_values", None)
            st.session_state.pop("annual_results", None)
            st.session_state.pop("individual_results", None)

    # Display selected companies
    if "selected_companies" in st.session_state:

        st.success(
            f"{len(st.session_state['selected_companies'])} companies selected."
        )

        st.dataframe(
            st.session_state["selected_companies"],
            use_container_width=True
        )

    # Historical Data
    st.subheader("Historical Data")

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

            with st.spinner("Downloading historical prices..."):

                historical_prices = get_historical_prices(
                    tickers,
                    years=testing_period
                )

                if historical_prices.empty:

                    st.error("No historical price data was returned.")

                else:

                    st.session_state["historical_prices"] = historical_prices

                    # Clear old performance results
                    st.session_state.pop("daily_values", None)
                    st.session_state.pop("annual_results", None)
                    st.session_state.pop("individual_results", None)

                    st.success("Historical prices downloaded successfully!")

    # Portfolio Performance Calculation
    st.subheader("Portfolio Performance")

    if st.button("Calculate Portfolio Performance"):

        if "historical_prices" not in st.session_state:

            st.warning(
                "Please download historical prices before calculating performance."
            )

        elif "selected_companies" not in st.session_state:

            st.warning(
                "Please select the top 10% of companies first."
            )

        else:

            tickers = (
                st.session_state["selected_companies"]["Ticker"]
                .dropna()
                .tolist()
            )

            try:

                daily_values, annual_results = calculate_portfolio_performance(
                    historical_prices=st.session_state["historical_prices"],
                    selected_tickers=tickers,
                    starting_investment=starting_investment
                )

                individual_results = calculate_individual_stock_performance(
                    historical_prices=st.session_state["historical_prices"],
                    selected_tickers=tickers,
                    starting_investment=starting_investment
                )

                st.session_state["daily_values"] = daily_values
                st.session_state["annual_results"] = annual_results
                st.session_state["individual_results"] = individual_results

            except Exception as e:

                st.error(f"Error calculating portfolio performance: {e}")

    # Display Performance Results
    if "daily_values" in st.session_state:

        daily_values = st.session_state["daily_values"]
        annual_results = st.session_state["annual_results"]

        # Final portfolio values
        portfolio_ending_value = daily_values[
            "Portfolio Value ($)"
        ].iloc[-1]

        spy_ending_value = daily_values[
            "SPY Value ($)"
        ].iloc[-1]

        portfolio_profit = portfolio_ending_value - starting_investment
        spy_profit = spy_ending_value - starting_investment

        portfolio_return = (
            portfolio_ending_value / starting_investment - 1
        ) * 100

        spy_return = (
            spy_ending_value / starting_investment - 1
        ) * 100

        outperformance = portfolio_return - spy_return

        # Summary
        st.subheader("Overall Performance")

        col1, col2 = st.columns(2)

        with col1:

            st.markdown("**Your Top 10% Portfolio**")

            st.metric(
                "Ending Value",
                f"${portfolio_ending_value:,.2f}",
                f"{portfolio_return:+.2f}%"
            )

            st.write(
                f"Total Profit: ${portfolio_profit:,.2f}"
            )

        with col2:

            st.markdown("**SPY Benchmark**")

            st.metric(
                "Ending Value",
                f"${spy_ending_value:,.2f}",
                f"{spy_return:+.2f}%"
            )

            st.write(
                f"Total Profit: ${spy_profit:,.2f}"
            )

        st.divider()

        st.metric(
            "Strategy Outperformance",
            f"{outperformance:+.2f} percentage points",
            f"${portfolio_ending_value - spy_ending_value:+,.2f} difference"
        )

        # Growth Chart
        st.subheader("Portfolio Growth Over Time")

        st.line_chart(
            daily_values,
            y=["Portfolio Value ($)", "SPY Value ($)"],
            use_container_width=True
        )

        # Individual Stock Performance
        st.subheader("Individual Company Performance")

        st.write(
            "See how each selected company performed "
            "during the testing period."
        )

        if "individual_results" in st.session_state:

            st.dataframe(
                st.session_state["individual_results"].round(2),
                use_container_width=True,
                hide_index=True
            )

        # Annual Results
        st.subheader("Annual Performance Comparison")

        st.dataframe(
            annual_results.round(2),
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Annual returns are based on calendar-year ending values. "
            "The first year may be a partial year depending on the "
            "historical data start date."
        )

    # Raw Historical Data
    if "historical_prices" in st.session_state:

        with st.expander("View Raw Historical Stock Prices"):

            st.dataframe(
                st.session_state["historical_prices"],
                use_container_width=True
            )

# ==========================================
# STRATEGY COMPARISON TAB
# ==========================================

with comparison_tab:

    st.subheader("Compare Two Screening Strategies")

    st.write(
        "Build two different screening strategies and compare "
        "how their selected stocks perform historically."
    )

    if "financial_df" not in st.session_state:

        st.warning(
            "Please go to the Stock Screener tab and retrieve "
            "financial data first."
        )

    else:

        st.success(
            f"Financial data available for "
            f"{len(st.session_state['financial_df'])} companies."
        )
         # ==========================================
        # STRATEGY A
        # ==========================================

        st.header("Strategy A")

        st.write("Choose the metrics and requirements for Strategy A.")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            a_ebit = st.checkbox("Use EBIT Enterprise Yield", value=True, key="a_ebit")
            a_ebit_threshold = st.number_input("Minimum EBIT Yield (%)", value=4.0, step=0.5, key="a_ebit_threshold")

        with col2:
            a_gross = st.checkbox("Use Gross Profits Yield", value=True, key="a_gross")
            a_gross_threshold = st.number_input("Minimum Gross Profits Yield (%)", value=5.0, step=0.5, key="a_gross_threshold")

        with col3:
            a_fcf = st.checkbox("Use FCF Yield", value=True, key="a_fcf")
            a_fcf_threshold = st.number_input("Minimum FCF Yield (%)", value=2.5, step=0.5, key="a_fcf_threshold")

        with col4:
            a_earnings = st.checkbox("Use Earnings Yield", value=True, key="a_earnings")
            a_earnings_threshold = st.number_input("Minimum Earnings Yield (%)", value=3.0, step=0.5, key="a_earnings_threshold")

        col5, col6, col7, col8 = st.columns(4)

        with col5:
            a_ebitda = st.checkbox("Use EBITDA Enterprise Yield", value=True, key="a_ebitda")
            a_ebitda_threshold = st.number_input("Minimum EBITDA Yield (%)", value=6.0, step=0.5, key="a_ebitda_threshold")

        with col6:
            a_roe = st.checkbox("Use ROE", value=True, key="a_roe")
            a_roe_threshold = st.number_input("Minimum ROE (%)", value=15.0, step=1.0, key="a_roe_threshold")

        with col7:
            a_debt = st.checkbox("Use Debt-to-EBITDA", value=True, key="a_debt")
            a_debt_threshold = st.number_input("Maximum Debt-to-EBITDA (x)", value=3.0, step=0.5, key="a_debt_threshold")

        with col8:
            a_revenue = st.checkbox("Use Revenue Enterprise Yield", value=True, key="a_revenue")
            a_revenue_threshold = st.number_input("Minimum Revenue Yield (%)", value=10.0, step=0.5, key="a_revenue_threshold")

        # ==========================================
        # STRATEGY B
        # ==========================================

        st.divider()

        st.header("Strategy B")

        st.write("Choose the metrics and requirements for Strategy B.")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            b_ebit = st.checkbox("Use EBIT Enterprise Yield", value=True, key="b_ebit")
            b_ebit_threshold = st.number_input("Minimum EBIT Yield (%)", value=4.0, step=0.5, key="b_ebit_threshold")

        with col2:
            b_gross = st.checkbox("Use Gross Profits Yield", value=True, key="b_gross")
            b_gross_threshold = st.number_input("Minimum Gross Profits Yield (%)", value=5.0, step=0.5, key="b_gross_threshold")

        with col3:
            b_fcf = st.checkbox("Use FCF Yield", value=True, key="b_fcf")
            b_fcf_threshold = st.number_input("Minimum FCF Yield (%)", value=2.5, step=0.5, key="b_fcf_threshold")

        with col4:
            b_earnings = st.checkbox("Use Earnings Yield", value=True, key="b_earnings")
            b_earnings_threshold = st.number_input("Minimum Earnings Yield (%)", value=3.0, step=0.5, key="b_earnings_threshold")

        col5, col6, col7, col8 = st.columns(4)

        with col5:
            b_ebitda = st.checkbox("Use EBITDA Enterprise Yield", value=True, key="b_ebitda")
            b_ebitda_threshold = st.number_input("Minimum EBITDA Yield (%)", value=6.0, step=0.5, key="b_ebitda_threshold")

        with col6:
            b_roe = st.checkbox("Use ROE", value=True, key="b_roe")
            b_roe_threshold = st.number_input("Minimum ROE (%)", value=15.0, step=1.0, key="b_roe_threshold")

        with col7:
            b_debt = st.checkbox("Use Debt-to-EBITDA", value=True, key="b_debt")
            b_debt_threshold = st.number_input("Maximum Debt-to-EBITDA (x)", value=3.0, step=0.5, key="b_debt_threshold")

        with col8:
            b_revenue = st.checkbox("Use Revenue Enterprise Yield", value=True, key="b_revenue")
            b_revenue_threshold = st.number_input("Minimum Revenue Yield (%)", value=10.0, step=0.5, key="b_revenue_threshold")


 
        # ==========================================
        # BUILD STRATEGY A THRESHOLDS
        # ==========================================

        thresholds_a = {}

        if a_ebit:
            thresholds_a["EBIT Enterprise Yield (%)"] = a_ebit_threshold

        if a_gross:
            thresholds_a["Gross Profits Yield (%)"] = a_gross_threshold

        if a_fcf:
            thresholds_a["FCF Yield (%)"] = a_fcf_threshold

        if a_earnings:
            thresholds_a["Earnings Yield (%)"] = a_earnings_threshold

        if a_ebitda:
            thresholds_a["EBITDA Enterprise Yield (%)"] = a_ebitda_threshold

        if a_roe:
            thresholds_a["ROE (%)"] = a_roe_threshold

        if a_debt:
            thresholds_a["Debt-to-EBITDA (x)"] = a_debt_threshold

        if a_revenue:
            thresholds_a["Revenue Enterprise Yield (%)"] = a_revenue_threshold

        # ==========================================
        # BUILD STRATEGY B THRESHOLDS
        # ==========================================

        thresholds_b = {}

        if b_ebit:
            thresholds_b["EBIT Enterprise Yield (%)"] = b_ebit_threshold

        if b_gross:
            thresholds_b["Gross Profits Yield (%)"] = b_gross_threshold

        if b_fcf:
            thresholds_b["FCF Yield (%)"] = b_fcf_threshold

        if b_earnings:
            thresholds_b["Earnings Yield (%)"] = b_earnings_threshold

        if b_ebitda:
            thresholds_b["EBITDA Enterprise Yield (%)"] = b_ebitda_threshold

        if b_roe:
            thresholds_b["ROE (%)"] = b_roe_threshold

        if b_debt:
            thresholds_b["Debt-to-EBITDA (x)"] = b_debt_threshold

        if b_revenue:
            thresholds_b["Revenue Enterprise Yield (%)"] = b_revenue_threshold

        st.divider()

        # ==========================================
        # SCREENING RULES
        # ==========================================

        st.header("Screening Rules")

        rule_col1, rule_col2 = st.columns(2)

        with rule_col1:

            st.subheader("Strategy A")

            rule_a = st.radio(
                "Strategy A rule",
                ["Pass All", "Pass Minimum"],
                key="rule_a"
            )

            minimum_a = None

            if rule_a == "Pass Minimum" and thresholds_a:

                minimum_a = st.number_input(
                    "Minimum metrics to pass (A)",
                    min_value=1,
                    max_value=len(thresholds_a),
                    value=1,
                    key="minimum_a"
                )

        with rule_col2:

            st.subheader("Strategy B")

            rule_b = st.radio(
                "Strategy B rule",
                ["Pass All", "Pass Minimum"],
                key="rule_b"
            )

            minimum_b = None

            if rule_b == "Pass Minimum" and thresholds_b:

                minimum_b = st.number_input(
                    "Minimum metrics to pass (B)",
                    min_value=1,
                    max_value=len(thresholds_b),
                    value=1,
                    key="minimum_b"
                )

        # ==========================================
        # RUN STRATEGY COMPARISON
        # ==========================================

        if st.button("Run Strategy Comparison", key="run_comparison"):

            if not thresholds_a or not thresholds_b:

                st.warning(
                    "Please select at least one metric for both strategies."
                )

            else:

                records = st.session_state["financial_df"].to_dict("records")

                results_a = screen_companies(
                    records,
                    thresholds_a,
                    rule="all" if rule_a == "Pass All" else "minimum",
                    minimum_passes=minimum_a
                )

                results_b = screen_companies(
                    records,
                    thresholds_b,
                    rule="all" if rule_b == "Pass All" else "minimum",
                    minimum_passes=minimum_b
                )

                st.session_state["comparison_a_results"] = results_a
                st.session_state["comparison_b_results"] = results_b

                st.success("Both strategies have been evaluated!")
        
        # ==========================================
        # DISPLAY SCREENING RESULTS
        # ==========================================

        if "comparison_a_results" in st.session_state:

            st.divider()

            st.header("Screening Results")

            result_col1, result_col2 = st.columns(2)

            with result_col1:

                st.subheader("Strategy A")

                st.dataframe(
                    st.session_state["comparison_a_results"],
                    use_container_width=True
                )

            with result_col2:

                st.subheader("Strategy B")

                st.dataframe(
                    st.session_state["comparison_b_results"],
                    use_container_width=True
                )
                
            # ==========================================
            # SCREENING COMPARISON SUMMARY
            # ==========================================

            st.divider()

            st.header("Strategy Comparison Summary")

            results_a = st.session_state["comparison_a_results"]
            results_b = st.session_state["comparison_b_results"]

            # Count screening outcomes
            def get_result_count(df, result):
                return (
                    df["Strategy Result"]
                    .astype(str)
                    .str.upper()
                    .eq(result.upper())
                    .sum()
                )

            comparison_summary = pd.DataFrame({
                "Measurement": [
                    "Companies Evaluated",
                    "Companies Passed",
                    "Companies Failed",
                    "Companies Incomplete",
                    "Average Metrics Passed"
                ],
                "Strategy A": [
                    len(results_a),
                    get_result_count(results_a, "PASS"),
                    get_result_count(results_a, "FAIL"),
                    get_result_count(results_a, "INCOMPLETE"),
                    results_a["Metrics Passed"].mean()
                ],
                "Strategy B": [
                    len(results_b),
                    get_result_count(results_b, "PASS"),
                    get_result_count(results_b, "FAIL"),
                    get_result_count(results_b, "INCOMPLETE"),
                    results_b["Metrics Passed"].mean()
                ]
            })

            st.dataframe(
                comparison_summary,
                use_container_width=True,
                hide_index=True
            )

            # Compare company selections
            passed_a = set(
                results_a.loc[
                    results_a["Strategy Result"] == "PASS",
                    "Ticker"
                ]
            )

            passed_b = set(
                results_b.loc[
                    results_b["Strategy Result"] == "PASS",
                    "Ticker"
                ]
            )

            shared_companies = sorted(passed_a & passed_b)
            unique_a = sorted(passed_a - passed_b)
            unique_b = sorted(passed_b - passed_a)

            st.subheader("Company Selection Differences")

            metric1, metric2, metric3 = st.columns(3)

            metric1.metric("Passed Both", len(shared_companies))
            metric2.metric("Only Strategy A", len(unique_a))
            metric3.metric("Only Strategy B", len(unique_b))

            with st.expander("Companies Passed by Both"):
                st.write(shared_companies)

            with st.expander("Companies Only Passed by Strategy A"):
                st.write(unique_a)

            with st.expander("Companies Only Passed by Strategy B"):
                st.write(unique_b)
            
            # ==========================================
            # TOP 10% STOCK SELECTION
            # ==========================================

            st.divider()

            st.header("Top 10% Stock Selection")

            # Rank companies independently
            ranked_a = select_top_companies(
                results_a,
                top_percent=10
            )

            ranked_b = select_top_companies(
                results_b,
                top_percent=10
            )

            # Keep selected companies
            selected_a = ranked_a[
                ranked_a["Selected"] == True
            ].copy()

            selected_b = ranked_b[
                ranked_b["Selected"] == True
            ].copy()

            # Save results
            st.session_state["comparison_a_ranked"] = ranked_a
            st.session_state["comparison_b_ranked"] = ranked_b

            st.session_state["comparison_a_selected"] = selected_a
            st.session_state["comparison_b_selected"] = selected_b

            # Display selection counts
            select_col1, select_col2 = st.columns(2)

            select_col1.metric(
                "Strategy A Selected",
                len(selected_a)
            )

            select_col2.metric(
                "Strategy B Selected",
                len(selected_b)
            )

            # Display selected companies
            display_col1, display_col2 = st.columns(2)

            with display_col1:

                st.subheader("Strategy A - Selected Stocks")

                st.dataframe(
                    selected_a,
                    use_container_width=True
                )

            with display_col2:

                st.subheader("Strategy B - Selected Stocks")

                st.dataframe(
                    selected_b,
                    use_container_width=True
                )

            # ==========================================
            # TOP 10% OVERLAP COMPARISON
            # ==========================================

            top_a = set(selected_a["Ticker"])
            top_b = set(selected_b["Ticker"])

            shared_top = sorted(top_a & top_b)
            unique_top_a = sorted(top_a - top_b)
            unique_top_b = sorted(top_b - top_a)

            st.subheader("Top 10% Selection Differences")

            overlap_col1, overlap_col2, overlap_col3 = st.columns(3)

            overlap_col1.metric(
                "Selected by Both",
                len(shared_top)
            )

            overlap_col2.metric(
                "Only Strategy A",
                len(unique_top_a)
            )

            overlap_col3.metric(
                "Only Strategy B",
                len(unique_top_b)
            )

            with st.expander("Stocks Selected by Both Strategies"):
                st.write(shared_top)

            with st.expander("Stocks Unique to Strategy A"):
                st.write(unique_top_a)

            with st.expander("Stocks Unique to Strategy B"):
                st.write(unique_top_b)
                        # ==========================================
            # HISTORICAL PERFORMANCE COMPARISON
            # ==========================================

            st.divider()

            st.header("Historical Performance Comparison")

            st.write(
                "Test both strategies against SPY using the same "
                "historical period and starting investment."
            )

            backtest_col1, backtest_col2 = st.columns(2)

            with backtest_col1:

                testing_period = st.selectbox(
                    "Historical Testing Period",
                    [1, 3, 5, 10],
                    index=2,
                    format_func=lambda x: f"{x} Years",
                    key="comparison_testing_period"
                )

            with backtest_col2:

                starting_investment = st.number_input(
                    "Starting Investment ($)",
                    min_value=1000,
                    max_value=1000000,
                    value=10000,
                    step=1000,
                    key="comparison_starting_investment"
                )

            if st.button(
                "Run Historical Comparison",
                key="run_historical_comparison"
            ):

                tickers_a = selected_a["Ticker"].tolist()
                tickers_b = selected_b["Ticker"].tolist()

                all_tickers = list(
                    dict.fromkeys(tickers_a + tickers_b)
                )

                with st.spinner("Retrieving historical stock prices..."):

                    try:

                        historical_prices = get_historical_prices(
                            all_tickers,
                            years=testing_period
                        )

                        # Use identical dates for both portfolios
                        common_tickers = all_tickers + ["SPY"]

                        common_prices = historical_prices[
                            common_tickers
                        ].dropna()

                        if len(common_prices) < 2:

                            st.error(
                                "Not enough common historical data "
                                "for all selected companies."
                            )

                        else:

                            # Strategy A performance
                            daily_a, annual_a = calculate_portfolio_performance(
                                common_prices,
                                tickers_a,
                                starting_investment
                            )

                            # Strategy B performance
                            daily_b, annual_b = calculate_portfolio_performance(
                                common_prices,
                                tickers_b,
                                starting_investment
                            )

                            # Individual company performance
                            individual_a = calculate_individual_stock_performance(
                                common_prices,
                                tickers_a,
                                starting_investment
                            )

                            individual_b = calculate_individual_stock_performance(
                                common_prices,
                                tickers_b,
                                starting_investment
                            )

                            # Save results
                            st.session_state["comparison_daily_a"] = daily_a
                            st.session_state["comparison_daily_b"] = daily_b

                            st.session_state["comparison_annual_a"] = annual_a
                            st.session_state["comparison_annual_b"] = annual_b

                            st.session_state["comparison_individual_a"] = individual_a
                            st.session_state["comparison_individual_b"] = individual_b

                            st.session_state["comparison_historical_prices"] = common_prices

                            st.success(
                                "Historical performance calculations completed!"
                            )

                    except Exception as e:

                        st.error(
                            f"Historical comparison failed: {e}"
                        )

            # ==========================================
            # DISPLAY HISTORICAL RESULTS
            # ==========================================

            if "comparison_daily_a" in st.session_state:

                daily_a = st.session_state["comparison_daily_a"]
                daily_b = st.session_state["comparison_daily_b"]

                individual_a = st.session_state["comparison_individual_a"]
                individual_b = st.session_state["comparison_individual_b"]

                # Combine portfolio values
                comparison_chart = pd.DataFrame({
                    "Strategy A": daily_a["Portfolio Value ($)"],
                    "Strategy B": daily_b["Portfolio Value ($)"],
                    "SPY": daily_a["SPY Value ($)"]
                })

                st.subheader("Portfolio Growth")

                st.line_chart(comparison_chart)

                # Calculate overall returns
                def calculate_comparison_metrics(values):

                    start_value = values.iloc[0]
                    end_value = values.iloc[-1]

                    total_return = (
                        end_value / start_value - 1
                    ) * 100

                    days = (
                        values.index[-1] - values.index[0]
                    ).days

                    cagr = (
                        (end_value / start_value) ** (365.25 / days) - 1
                    ) * 100

                    return total_return, cagr, end_value

                a_return, a_cagr, a_ending = calculate_comparison_metrics(
                    comparison_chart["Strategy A"]
                )

                b_return, b_cagr, b_ending = calculate_comparison_metrics(
                    comparison_chart["Strategy B"]
                )

                spy_return, spy_cagr, spy_ending = calculate_comparison_metrics(
                    comparison_chart["SPY"]
                )

                st.subheader("Overall Performance")

                performance_summary = pd.DataFrame({
                    "Measurement": [
                        "Total Return (%)",
                        "CAGR (%)",
                        "Ending Portfolio Value ($)",
                        "Outperformance vs SPY (%)"
                    ],
                    "Strategy A": [
                        a_return,
                        a_cagr,
                        a_ending,
                        a_return - spy_return
                    ],
                    "Strategy B": [
                        b_return,
                        b_cagr,
                        b_ending,
                        b_return - spy_return
                    ],
                    "SPY": [
                        spy_return,
                        spy_cagr,
                        spy_ending,
                        0
                    ]
                })

                st.dataframe(
                    performance_summary,
                    use_container_width=True,
                    hide_index=True
                )

                # Individual stock results
                st.divider()

                st.header("Individual Stock Performance")

                stock_col1, stock_col2 = st.columns(2)

                with stock_col1:

                    st.subheader("Strategy A")

                    st.dataframe(
                        individual_a,
                        use_container_width=True
                    )

                with stock_col2:

                    st.subheader("Strategy B")

                    st.dataframe(
                        individual_b,
                        use_container_width=True
                    )







