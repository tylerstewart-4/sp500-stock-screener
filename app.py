
import streamlit as st
import pandas as pd

from data_sources.yahoo_finance import get_company_data
import data_sources.yahoo_finance as yahoo_finance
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
sp500 = sp500.head(20)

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

    # ==========================================
    # HISTORICAL FINANCIAL DATA
    # ==========================================

    st.divider()

    st.subheader("Historical Financial Data")

    st.write(
        "Retrieve historical financial statements for the first "
        "25 companies in the S&P 500."
    )

    backtest_company_limit = 25

    if st.button("Retrieve Historical Financial Data"):

        historical_tickers = (
            pd.read_csv("data/sp500_tickers.csv")
            .head(backtest_company_limit)["Ticker"]
            .dropna()
            .tolist()
        )

        historical_results = []
        failed_tickers = []

        progress_bar = st.progress(0)
        status_text = st.empty()

        with st.spinner("Retrieving historical financial data..."):

            for i, ticker in enumerate(historical_tickers, start=1):

                status_text.write(
                    f"Retrieving {ticker} ({i} of {len(historical_tickers)})..."
                )

                try:

                    company_history = (
                        yahoo_finance.get_historical_company_data(ticker)
                    )

                    if not company_history.empty:
                        historical_results.append(company_history)

                    else:
                        failed_tickers.append(ticker)

                except Exception:
                    failed_tickers.append(ticker)

                progress_bar.progress(i / len(historical_tickers))

        if historical_results:

            historical_financial_data = pd.concat(
                historical_results,
                ignore_index=True
            )

            st.session_state["historical_financial_data"] = (
                historical_financial_data
            )

            # Clear previous calculated metrics
            st.session_state.pop("historical_metrics", None)

            st.success(
                f"Retrieved historical data for "
                f"{historical_financial_data['Ticker'].nunique()} companies."
            )

            st.write(
                f"Historical reporting periods retrieved: "
                f"{len(historical_financial_data)}"
            )

        else:

            st.error("No historical financial data was retrieved.")

        if failed_tickers:

            st.warning(
                f"Could not retrieve data for: {', '.join(failed_tickers)}"
            )

    # ==========================================
    # CALCULATE HISTORICAL VALUATION METRICS
    # ==========================================

    if "historical_financial_data" in st.session_state:

        historical_data = st.session_state["historical_financial_data"]

        historical_metrics = []

        for _, row in historical_data.iterrows():

            company_data = row.to_dict()

            metrics = calculate_all_metrics(company_data)

            metrics["Fiscal Period End"] = row["Fiscal Period End"]

            historical_metrics.append(metrics)

        historical_metrics_df = pd.DataFrame(historical_metrics)

        st.session_state["historical_metrics"] = historical_metrics_df

        st.success(
            "Historical valuation metrics calculated successfully!"
        )

        with st.expander("View Historical Valuation Metrics"):

            st.dataframe(
                historical_metrics_df,
                use_container_width=True
            )

        with st.expander("View Original Historical Financial Data"):

            st.dataframe(
                historical_data,
                use_container_width=True
            )
    
    # ==========================================
    # HISTORICAL STRATEGY SCREENING
    # ==========================================

    st.divider()

    st.subheader("Historical Strategy Screening")

    if "historical_metrics" in st.session_state:

        historical_metrics_df = st.session_state["historical_metrics"]

        if not thresholds:

            st.warning(
                "Please select at least one metric in the Stock Screener."
            )

        else:

            # Create annual historical screening dates
            fiscal_dates = pd.to_datetime(
                historical_metrics_df["Fiscal Period End"]
            )

            first_year = int(fiscal_dates.dt.year.min())
            current_date = pd.Timestamp.today().normalize()

            rebalance_years = range(
                first_year + 1,
                current_date.year + 1
            )

            historical_rebalance_dates = [
                (
                    pd.Timestamp(year, 12, 31)
                    if year < current_date.year
                    else current_date
                )
                for year in rebalance_years
            ]

            if historical_rebalance_dates:

                selected_rebalance_date = st.selectbox(
                    "Historical screening date",
                    historical_rebalance_dates,
                    format_func=lambda date: date.strftime("%B %d, %Y")
                )

                st.caption(
                    "Financial statements are assumed to become available "
                    "90 days after their fiscal period end."
                )

                if st.button("Run Historical Screening"):

                    historical_companies = []

                    for ticker, company_history in (
                        historical_metrics_df.groupby("Ticker")
                    ):

                        company_history = company_history.copy()

                        company_history["Fiscal Period End"] = pd.to_datetime(
                            company_history["Fiscal Period End"]
                        )

                        # Estimate when financial statements became available
                        company_history["Available Date"] = (
                            company_history["Fiscal Period End"]
                            + pd.Timedelta(days=90)
                        )

                        # Only use information available by the screening date
                        available_data = company_history[
                            company_history["Available Date"]
                            <= selected_rebalance_date
                        ]

                        if not available_data.empty:

                            latest_record = (
                                available_data
                                .sort_values("Fiscal Period End")
                                .iloc[-1]
                            )

                            historical_companies.append(
                                latest_record.drop(
                                    ["Fiscal Period End", "Available Date"],
                                    errors="ignore"
                                ).to_dict()
                            )

                    if not historical_companies:

                        st.warning(
                            "No historical financial data was available "
                            "for this screening date."
                        )

                    else:

                        # Apply the existing screening strategy
                        historical_screening_results = screen_companies(
                            historical_companies,
                            thresholds,
                            rule=(
                                "all"
                                if rule_choice == "Pass All"
                                else "minimum"
                            ),
                            minimum_passes=minimum_passes
                        )

                        st.session_state[
                            "historical_screening_results"
                        ] = historical_screening_results

                        # Only companies that passed are eligible
                        passing_companies = (
                            historical_screening_results[
                                historical_screening_results[
                                    "Strategy Result"
                                ] == "PASS"
                            ].copy()
                        )

                        if not passing_companies.empty:

                            ranked_historical_results = select_top_companies(
                                passing_companies,
                                top_percent=10
                            )

                            st.session_state[
                                "historical_ranked_results"
                            ] = ranked_historical_results

                            st.session_state[
                                "historical_selected_companies"
                            ] = ranked_historical_results[
                                ranked_historical_results["Selected"]
                            ]

                        else:

                            st.session_state.pop(
                                "historical_ranked_results", None
                            )

                            st.session_state.pop(
                                "historical_selected_companies", None
                            )

                # Display historical screening results
                if "historical_screening_results" in st.session_state:

                    st.subheader("Historical Screening Results")

                    historical_results = st.session_state[
                        "historical_screening_results"
                    ]

                    st.write(
                        f"Companies evaluated: {len(historical_results)}"
                    )

                    st.write(
                        "Companies passing strategy:",
                        len(
                            historical_results[
                                historical_results["Strategy Result"]
                                == "PASS"
                            ]
                        )
                    )

                    st.dataframe(
                        historical_results,
                        use_container_width=True
                    )

                # Display selected top 10%
                if "historical_selected_companies" in st.session_state:

                    st.subheader("Selected Historical Companies")

                    selected_historical = st.session_state[
                        "historical_selected_companies"
                    ]

                    st.success(
                        f"{len(selected_historical)} companies selected "
                        f"for the historical portfolio."
                    )

                    st.dataframe(
                        selected_historical,
                        use_container_width=True
                    )

                elif (
                    "historical_screening_results" in st.session_state
                    and st.session_state[
                        "historical_screening_results"
                    ]["Strategy Result"].eq("PASS").sum() == 0
                ):

                    st.warning(
                        "No companies passed the selected screening strategy."
                    )

    # ==========================================
    # EXISTING PORTFOLIO STRATEGY SELECTION
    # ==========================================

    st.divider()

    st.subheader("Strategy Selection")

    st.write(
        "This existing portfolio test uses the companies selected "
        "by your Stock Screener. Historical financial screening "
        "will replace this process in a later step."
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

    # ==========================================
    # HISTORICAL STOCK PRICES
    # ==========================================

    st.subheader("Historical Stock Prices")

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

                    st.session_state.pop("daily_values", None)
                    st.session_state.pop("annual_results", None)
                    st.session_state.pop("individual_results", None)

                    st.success(
                        "Historical prices downloaded successfully!"
                    )

    # ==========================================
    # PORTFOLIO PERFORMANCE
    # ==========================================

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

                st.error(
                    f"Error calculating portfolio performance: {e}"
                )

    # ==========================================
    # DISPLAY PERFORMANCE RESULTS
    # ==========================================

    if "daily_values" in st.session_state:

        daily_values = st.session_state["daily_values"]
        annual_results = st.session_state["annual_results"]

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

    # Raw Historical Prices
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
                
# ==========================================
# GUIDE & EXPLANATIONS TAB
# ==========================================

with guide_tab:

    st.title("Guide & Explanations")

    st.write(
        "This guide explains the financial metrics used in the stock screener, "
        "how each section of the application works, and how to interpret the results."
    )

    st.divider()

    # ==========================================
    # SECTION 1: FINANCIAL METRICS
    # ==========================================

    st.header("1. Understanding the Financial Metrics")

    st.write(
        "The application uses eight financial metrics to evaluate companies. "
        "These metrics focus on valuation, profitability, and financial health."
    )

    with st.expander("EBIT Enterprise Yield (%)", expanded=True):

        st.markdown("""
        **What it measures:**

        Measures a company's operating earnings relative to its total enterprise value.

        **Formula:**

        EBIT / Enterprise Value × 100

        **How to interpret it:**

        A higher percentage generally suggests that a company generates more operating
        earnings relative to its total business value.

        **Screening preference:** Higher is generally preferred.
        """)

    with st.expander("Gross Profits Yield (%)"):

        st.markdown("""
        **What it measures:**

        Compares a company's gross profit to its enterprise value.

        **Formula:**

        Gross Profit / Enterprise Value × 100

        **How to interpret it:**

        A higher percentage means the company generates more gross profit relative
        to its total business value.

        **Screening preference:** Higher is generally preferred.
        """)

    with st.expander("Free Cash Flow (FCF) Yield (%)"):

        st.markdown("""
        **What it measures:**

        Measures how much free cash flow a company generates relative to its enterprise value.

        **Formula:**

        Free Cash Flow / Enterprise Value × 100

        **How to interpret it:**

        A higher percentage generally indicates that a company generates more cash
        relative to its total business value. Free cash flow is the cash remaining
        after capital expenditures.

        **Screening preference:** Higher is generally preferred.
        """)

    with st.expander("Earnings Yield (%)"):

        st.markdown("""
        **What it measures:**

        Measures a company's net income relative to its market capitalization.

        **Formula:**

        Net Income / Market Capitalization × 100

        **How to interpret it:**

        Earnings yield is the inverse of the Price-to-Earnings (P/E) ratio.
        A higher percentage generally means investors are paying less for each
        dollar of company earnings.

        **Screening preference:** Higher is generally preferred.
        """)

    with st.expander("EBITDA Enterprise Yield (%)"):

        st.markdown("""
        **What it measures:**

        Compares a company's EBITDA to its enterprise value.

        EBITDA means earnings before interest, taxes, depreciation, and amortization.

        **Formula:**

        EBITDA / Enterprise Value × 100

        **How to interpret it:**

        A higher percentage generally indicates more EBITDA relative to the company's
        total business value.

        **Screening preference:** Higher is generally preferred.
        """)

    with st.expander("Revenue Enterprise Yield (%)"):

        st.markdown("""
        **What it measures:**

        Compares a company's revenue to its enterprise value.

        **Formula:**

        Revenue / Enterprise Value × 100

        **How to interpret it:**

        A higher percentage means the company generates more revenue relative
        to its total business value.

        However, revenue does not account for operating costs or profitability.
        A company can have high revenue but still lose money.

        **Screening preference:** Higher is generally preferred.
        """)

    with st.expander("Return on Equity (ROE %)"):

        st.markdown("""
        **What it measures:**

        Measures how effectively a company generates net income using shareholders' equity.

        **Formula:**

        Net Income / Shareholders' Equity × 100

        **How to interpret it:**

        A higher percentage generally indicates that a company generates more
        profit relative to the equity invested in the business.

        Extremely high ROE should be investigated because it can sometimes result
        from high debt or unusually low shareholders' equity.

        **Screening preference:** Higher is generally preferred.
        """)

    with st.expander("Debt-to-EBITDA (x)"):

        st.markdown("""
        **What it measures:**

        Compares a company's total debt to its EBITDA.

        **Formula:**

        Total Debt / EBITDA

        **How to interpret it:**

        This ratio gives an indication of how large a company's debt is relative
        to its operating earnings.

        For example, a ratio of 2.0x means total debt is twice the company's EBITDA.

        A lower ratio generally indicates less debt relative to earnings.

        **Screening preference:** Lower is generally preferred.
        """)

    st.divider()

    # ==========================================
    # SECTION 2: STOCK SCREENER
    # ==========================================

    st.header("2. How the Stock Screener Works")

    st.write("""
    The Stock Screener evaluates companies using financial metrics and
    user-selected thresholds.

    **How to use it:**

    1. Retrieve financial data for the available S&P 500 companies.
    2. Select the financial metrics you want to evaluate.
    3. Set a minimum or maximum threshold for each metric.
    4. Choose a screening rule.
    5. Run the screening strategy to view the results.
    """)

    st.subheader("Screening Rules")

    st.markdown("""
    - **Pass All:** A company must pass every selected metric to pass the strategy.
    - **Pass Minimum:** A company only needs to pass the minimum number of selected
      metrics set by the user.

    A company can pass some metrics and fail others. The results show how many
    metrics it passed, failed, or had missing data for.
    """)

    st.subheader("BUY / HOLD / SELL Classifications")

    st.markdown("""
    The user can adjust the minimum number of metrics a company must pass
    to receive a BUY or HOLD classification.

    - **BUY:** Meets or exceeds the BUY threshold.
    - **HOLD:** Meets the HOLD threshold but does not reach the BUY threshold.
    - **SELL:** Does not reach the HOLD threshold.

    These classifications are based on the number of metrics passed.
    They are screening labels, not personalized investment recommendations.
    """)

    st.divider()

    # ==========================================
    # SECTION 3: BACKTESTING
    # ==========================================

    st.header("3. How Backtesting Works")

    st.write("""
    Backtesting uses historical stock prices to examine how a selected group
    of companies would have performed over a previous period.
    """)

    st.subheader("What the Backtesting Tab Does")

    st.markdown("""
    1. Uses the companies selected by the screening strategy.
    2. Retrieves historical stock price data.
    3. Calculates the performance of an equally weighted portfolio.
    4. Compares the portfolio against SPY, an ETF that tracks the S&P 500.
    5. Displays portfolio growth and performance results.
    """)

    st.subheader("Understanding the Results")

    st.markdown("""
    - **Total Return:** The overall percentage gain or loss during the testing period.
    - **CAGR:** Compound Annual Growth Rate. The average annual growth rate
      that would produce the same overall return.
    - **Ending Value:** How much the original investment would be worth at the end.
    - **SPY Comparison:** Shows whether the selected portfolio performed better
      or worse than the S&P 500 benchmark.
    - **Annual Returns:** Shows how the portfolio performed in each calendar year.
    """)

    st.info(
        "The portfolio calculation assumes an equal initial investment in each "
        "selected stock and does not rebalance the portfolio afterward."
    )

    st.divider()

    # ==========================================
    # SECTION 4: STRATEGY COMPARISON
    # ==========================================

    st.header("4. How Strategy Comparison Works")

    st.write("""
    The Strategy Comparison tab allows users to build two different screening
    strategies and compare their results.
    """)

    st.subheader("Building Two Strategies")

    st.markdown("""
    - **Strategy A:** Build a screening strategy using your own selected metrics
      and thresholds.
    - **Strategy B:** Build a second strategy independently using different
      metrics or thresholds.

    Both strategies are evaluated against the same company universe.
    """)

    st.subheader("What You Can Learn")

    st.markdown("""
    - **Pass / Fail / Incomplete:** Compare how many companies meet each strategy's rules.
    - **Ticker Overlap:** Identify companies selected by both strategies.
    - **Unique Companies:** See which companies are selected by only one strategy.
    - **Top Company Selection:** Compare the highest-ranked companies from each strategy.
    - **Historical Performance:** Compare both portfolios against SPY.
    - **Individual Stock Performance:** Identify which selected companies contributed
      the most or least to the portfolio's results.
    """)

    st.divider()

    # ==========================================
    # SECTION 5: LIMITATIONS
    # ==========================================

    st.header("5. Important Limitations")

    st.markdown("""
    **Historical performance does not guarantee future results.**

    There are several limitations to consider when using this application:

    - **Look-Ahead Bias:** The current financial metrics are used to select companies
      before examining their historical performance. This means the backtest may
      use information that would not have been available at the time.
    - **Survivorship Bias:** The application uses the current S&P 500 company list.
      Companies that were previously in the index but are no longer included may
      be excluded from the analysis.
    - **No Rebalancing:** The historical portfolio calculation uses equal initial
      allocations and does not automatically rebalance the holdings.
    - **Limited Metrics:** Financial ratios cannot capture every factor that affects
      a company's stock price.
    - **Market Conditions:** Interest rates, economic conditions, competition,
      and unexpected events can all affect future performance.
    - **Data Limitations:** Financial data and historical prices may contain missing
      values or inaccuracies.

    **The purpose of this application is to support financial analysis and strategy
    testing. Its results should not be treated as guaranteed investment outcomes.**
    """)

    st.divider()

    st.caption(
        "S&P 500 Quantitative Value Screener | Educational and analytical tool"
    )




# TEMPORARY AAPL HISTORICAL DATA TEST

st.header("AAPL Historical Financial Data Test")

try:
    test_data = yahoo_finance.get_historical_company_data("AAPL")

    if test_data.empty:
        st.warning("No historical financial data was returned.")
    else:
        st.success("Historical data retrieved successfully!")

        st.subheader("Historical Financial Data")
        st.dataframe(test_data, width="stretch")

        st.subheader("Missing Values by Column")
        missing_values = test_data.isna().sum()

        st.dataframe(
            missing_values.rename("Missing Values").to_frame(),
            width="stretch"
        )

        st.write("Number of reporting periods:", len(test_data))

except Exception as error:
    st.error(f"Historical data test failed: {error}")
st.subheader("Reporting Periods With Missing Data")

missing_rows = test_data[test_data.isna().any(axis=1)]

st.dataframe(
    missing_rows,
    width="stretch"
)

