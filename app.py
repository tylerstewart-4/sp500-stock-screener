
import streamlit as st
import pandas as pd
import altair as alt

from data_sources.yahoo_finance import get_company_data
import data_sources.yahoo_finance as yahoo_finance

from calculations.valuation_metrics import calculate_all_metrics
from screening.strategy_builder import screen_companies

from backtesting.historical_data import get_historical_prices
from backtesting.strategy_testing import (
    select_top_companies,
    rank_strategy_companies,
    calculate_portfolio_performance,
    calculate_annual_rebalanced_performance,
    calculate_individual_stock_performance,
    build_annual_strategy_selections
)
st.set_page_config(
    page_title="S&P 500 Stock Screener",
    page_icon="📈",
    layout="wide"
)


st.markdown("""
<style>
    .stApp {
        background-color: #f7f9fc;
        color: #172b4d;
    }
    [data-testid="stHeader"] {
        background-color: rgba(255, 255, 255, 0.92);
    }
    [data-testid="stSidebar"] {
        background-color: #ffffff;
    }
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1450px;
    }
    h1, h2, h3 {
        color: #17365d;
        letter-spacing: -0.02em;
    }
    [data-testid="stMetric"] {
        background-color: #ffffff;
        border: 1px solid #e3eaf3;
        border-radius: 12px;
        padding: 16px 18px;
        box-shadow: 0 2px 8px rgba(25, 50, 85, 0.05);
    }
    [data-testid="stMetricLabel"] {
        color: #52657d;
        font-weight: 600;
    }
    [data-testid="stMetricValue"] {
        color: #17365d;
    }
    div.stButton > button {
        background-color: #245b9e;
        color: white;
        border: 1px solid #245b9e;
        border-radius: 8px;
        font-weight: 600;
        padding: 0.5rem 1rem;
    }
    div.stButton > button:hover {
        background-color: #194675;
        border-color: #194675;
        color: white;
    }
    [data-testid="stDataFrame"], [data-testid="stTable"] {
        border: 1px solid #e3eaf3;
        border-radius: 10px;
        overflow: hidden;
    }
    hr {
        border-color: #e3eaf3;
    }
    [data-testid="stVegaLiteChart"],
    [data-testid="stArrowVegaLiteChart"] {
        background: #ffffff !important;
        border: 1px solid #e3eaf3;
        border-radius: 10px;
        padding: 10px;
    }
    /* Keep Altair/Vega chart hover and click tooltips light and readable */
    .vg-tooltip,
    .vega-embed .vg-tooltip {
        background: #ffffff !important;
        color: #172b4d !important;
        border: 1px solid #cbd7e5 !important;
        border-radius: 8px !important;
        box-shadow: 0 3px 12px rgba(25, 50, 85, 0.14) !important;
    }
    .vg-tooltip table,
    .vg-tooltip tr,
    .vg-tooltip td,
    .vg-tooltip th {
        background: #ffffff !important;
        color: #172b4d !important;
        border-color: #e3eaf3 !important;
    }

/* GLOBAL READABILITY OVERRIDES: use dark text throughout the app */
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"],
[data-testid="stSidebar"], [data-testid="stHeader"], .stMarkdown,
.stText, .stCaption, label, p, span, div, li, td, th,
[data-testid="stWidgetLabel"], [data-testid="stMarkdownContainer"],
[data-testid="stMetricLabel"], [data-testid="stMetricValue"],
[data-testid="stMetricDelta"], [data-testid="stExpander"],
[data-testid="stTabs"] button, [role="tab"] {
    color: #172b4d !important;
}

/* Keep headings dark and clear */
h1, h2, h3, h4, h5, h6 {
    color: #17365d !important;
}

/* Inputs and dropdowns */
input, textarea, select,
[data-baseweb="input"] input,
[data-baseweb="select"] *,
[data-baseweb="textarea"] textarea {
    color: #172b4d !important;
    -webkit-text-fill-color: #172b4d !important;
}

/* Buttons use a light background so dark text remains readable */
div.stButton > button,
div.stDownloadButton > button,
[data-testid="stFormSubmitButton"] button {
    color: #172b4d !important;
    background-color: #e8f0fb !important;
    border-color: #b8cbe3 !important;
}
div.stButton > button:hover,
div.stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] button:hover {
    color: #10243d !important;
    background-color: #d7e5f7 !important;
}

/* Ensure placeholders are still readable */
input::placeholder, textarea::placeholder {
    color: #65758b !important;
    -webkit-text-fill-color: #65758b !important;
}

/* LIGHT THEME FIXES FOR STREAMLIT / BASEWEB CONTROLS */
/* Number inputs, text inputs, dropdowns and text areas */
[data-testid="stNumberInput"] [data-baseweb="input"] > div,
[data-testid="stTextInput"] [data-baseweb="input"] > div,
[data-testid="stTextArea"] [data-baseweb="textarea"] > div,
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div {
    background-color: #ffffff !important;
    border: 1px solid #b8cbe3 !important;
    color: #172b4d !important;
}

[data-testid="stNumberInput"] input,
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] [data-baseweb="select"] *,
[data-testid="stMultiSelect"] [data-baseweb="select"] * {
    background-color: transparent !important;
    color: #172b4d !important;
    -webkit-text-fill-color: #172b4d !important;
}

/* Number input increment/decrement buttons */
[data-testid="stNumberInput"] button {
    background-color: #edf3fa !important;
    color: #245b9e !important;
    border-color: #d4dfec !important;
}

/* Slider track, filled track and handle */
[data-testid="stSlider"] [data-baseweb="slider"] [role="slider"] {
    background-color: #245b9e !important;
    border: 2px solid #ffffff !important;
    box-shadow: 0 0 0 1px #245b9e !important;
}
[data-testid="stSlider"] [data-baseweb="slider"] [data-testid="stTickBar"] {
    background-color: #d8e2ee !important;
}
[data-testid="stSlider"] [data-baseweb="slider"] div[role="presentation"] {
    color: #172b4d !important;
}

/* Success, warning, error and information messages */
[data-testid="stAlert"] {
    background-color: #eef6f0 !important;
    border: 1px solid #c9dfce !important;
    color: #173d2b !important;
}
[data-testid="stAlert"] * {
    color: #173d2b !important;
    -webkit-text-fill-color: #173d2b !important;
}

/* Expanders and their headers */
[data-testid="stExpander"] {
    background-color: #ffffff !important;
    border: 1px solid #d5dfeb !important;
    border-radius: 8px !important;
}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary:hover {
    background-color: #ffffff !important;
    color: #172b4d !important;
}
[data-testid="stExpander"] summary * {
    color: #172b4d !important;
    -webkit-text-fill-color: #172b4d !important;
}

/* Tabs: keep labels visible against the light page */
[data-testid="stTabs"] button,
[data-testid="stTabs"] button p,
[data-testid="stTabs"] [role="tab"] {
    color: #172b4d !important;
    -webkit-text-fill-color: #172b4d !important;
}
[data-testid="stTabs"] [role="tab"]:hover {
    color: #245b9e !important;
}

/* Stronger BaseWeb overrides for Streamlit's rendered controls */
[data-testid="stNumberInput"] [data-baseweb="input"],
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stTextArea"] [data-baseweb="textarea"],
[data-testid="stSelectbox"] [data-baseweb="select"],
[data-testid="stMultiSelect"] [data-baseweb="select"] {
    background: #ffffff !important;
    color: #172b4d !important;
}
[data-testid="stNumberInput"] [data-baseweb="input"] > div,
[data-testid="stTextInput"] [data-baseweb="input"] > div,
[data-testid="stTextArea"] [data-baseweb="textarea"] > div,
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div {
    background: #ffffff !important;
    border-color: #b8cbe3 !important;
}
[data-testid="stNumberInput"] input,
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea {
    background: #ffffff !important;
    color: #172b4d !important;
    -webkit-text-fill-color: #172b4d !important;
}
[data-testid="stSlider"] [data-baseweb="slider"] [role="presentation"] {
    background: #d8e2ee !important;
}
[data-testid="stSlider"] [data-baseweb="slider"] [role="slider"] {
    background: #245b9e !important;
    border: 2px solid #ffffff !important;
}
[data-testid="stAlert"],
[data-testid="stAlert"] > div {
    background: #eef6f0 !important;
    color: #173d2b !important;
}
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] div {
    color: #173d2b !important;
    -webkit-text-fill-color: #173d2b !important;
}

</style>
""", unsafe_allow_html=True)



def style_light_chart(chart, height=320):
    """Apply a consistent white chart background and dark, readable labels."""
    return (
        chart.properties(height=height, background="#ffffff")
        .configure_view(fill="#ffffff", stroke="#e3eaf3")
        .configure_axis(
            labelColor="#172b4d",
            titleColor="#172b4d",
            gridColor="#e8edf4",
            domainColor="#9aabc0",
            tickColor="#9aabc0"
        )
        .configure_legend(labelColor="#172b4d", titleColor="#172b4d")
        .configure_title(color="#17365d")
    )

def make_light_bar_chart(data, category_col, value_col, title=None):
    chart = alt.Chart(data).mark_bar(color="#4f81bd", cornerRadiusEnd=4).encode(
        x=alt.X(f"{value_col}:Q", title=value_col, axis=alt.Axis(labelColor="#172b4d", titleColor="#172b4d")),
        y=alt.Y(f"{category_col}:N", sort="-x", title=None, axis=alt.Axis(labelColor="#172b4d")),
        tooltip=[category_col, alt.Tooltip(f"{value_col}:Q", format=".2f")]
    )
    if title:
        chart = chart.properties(title=title)
    return style_light_chart(chart)

def make_light_line_chart(data, title=None):
    plot_data = data.copy().reset_index()
    date_col = plot_data.columns[0]
    plot_data = plot_data.melt(id_vars=[date_col], var_name="Series", value_name="Value")
    chart = alt.Chart(plot_data).mark_line(strokeWidth=2.5).encode(
        x=alt.X(f"{date_col}:T", title=None, axis=alt.Axis(labelColor="#172b4d", titleColor="#172b4d")),
        y=alt.Y("Value:Q", title="Portfolio Value ($)", axis=alt.Axis(labelColor="#172b4d", titleColor="#172b4d")),
        color=alt.Color("Series:N", scale=alt.Scale(range=["#245b9e", "#e09f3e", "#3a8f65"]), legend=alt.Legend(title=None)),
        tooltip=[alt.Tooltip(f"{date_col}:T", title="Date"), "Series", alt.Tooltip("Value:Q", format=",.2f")]
    )
    if title:
        chart = chart.properties(title=title)
    return style_light_chart(chart, height=360)

st.title("📈 S&P 500 Quantitative Value Screener")

# Load S&P 500 companies
all_sp500 = pd.read_csv("data/sp500_tickers.csv")

# Choose how many companies to analyze
company_limit = st.slider(
    "Number of companies to analyze",
    min_value=25,
    max_value=500,
    value=25,
    step=25
)

# Apply the same limit to the Stock Screener and Backtesting
sp500 = all_sp500.head(company_limit)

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

    # Dashboard summary cards
    financial_df_cards = st.session_state.get("financial_df", pd.DataFrame())
    screening_df_cards = st.session_state.get("screening_results", pd.DataFrame())

    companies_analyzed = len(financial_df_cards)

    if (
        not screening_df_cards.empty
        and "Strategy Result" in screening_df_cards.columns
    ):
        companies_passing = (
            screening_df_cards["Strategy Result"] == "PASS"
        ).sum()
    else:
        companies_passing = 0

    if (
        not financial_df_cards.empty
        and "EBIT Enterprise Yield (%)" in financial_df_cards.columns
    ):
        average_ebit_yield = pd.to_numeric(
            financial_df_cards["EBIT Enterprise Yield (%)"],
            errors="coerce"
        ).mean()
        average_ebit_display = (
            f"{average_ebit_yield:.2f}%"
            if pd.notna(average_ebit_yield) else "N/A"
        )
    else:
        average_ebit_display = "N/A"

    if (
        not financial_df_cards.empty
        and "FCF Yield (%)" in financial_df_cards.columns
    ):
        average_fcf_yield = pd.to_numeric(
            financial_df_cards["FCF Yield (%)"],
            errors="coerce"
        ).mean()
        average_fcf_display = (
            f"{average_fcf_yield:.2f}%"
            if pd.notna(average_fcf_yield) else "N/A"
        )
    else:
        average_fcf_display = "N/A"

    st.subheader("Screener Overview")
    summary_col1, summary_col2, summary_col3, summary_col4 = st.columns(4)

    summary_col1.metric("Companies Analyzed", f"{companies_analyzed:,}")
    summary_col2.metric("Companies Passing", f"{companies_passing:,}")
    summary_col3.metric("Average EBIT Yield", average_ebit_display)
    summary_col4.metric("Average FCF Yield", average_fcf_display)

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
        # VISUAL DASHBOARD
        # ==========================================

        st.divider()
        st.header("Visual Dashboard")
        st.caption(
            "Charts update using the financial data and screening results "
            "retrieved above."
        )

        financial_chart_data = st.session_state.get(
            "financial_df", pd.DataFrame()
        ).copy()

        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:
            st.subheader("Average Valuation Yields")
            yield_columns = [
                "EBIT Enterprise Yield (%)",
                "Gross Profits Yield (%)",
                "FCF Yield (%)",
                "Earnings Yield (%)"
            ]
            available_yields = [
                column for column in yield_columns
                if column in financial_chart_data.columns
            ]

            if available_yields:
                yield_averages = financial_chart_data[available_yields].apply(
                    pd.to_numeric, errors="coerce"
                ).mean().dropna()
                if not yield_averages.empty:
                    yield_chart_df = yield_averages.rename_axis("Metric").reset_index(name="Average Yield (%)")
                    yield_chart = make_light_bar_chart(
                        yield_chart_df, "Metric", "Average Yield (%)"
                    )
                    st.altair_chart(yield_chart, use_container_width=True)
                else:
                    st.info("No usable yield data is available yet.")
            else:
                st.info("Retrieve financial data to display valuation charts.")

        with chart_col2:
            st.subheader("BUY / HOLD / SELL Breakdown")
            classification_data = st.session_state.get(
                "investment_classifications", pd.DataFrame()
            )
            if (
                not classification_data.empty
                and "Investment Decision" in classification_data.columns
            ):
                decision_counts = (
                    classification_data["Investment Decision"]
                    .value_counts()
                    .reindex(["BUY", "HOLD", "SELL"], fill_value=0)
                )
                decision_chart_df = decision_counts.rename_axis("Decision").reset_index(name="Companies")
                decision_chart = make_light_bar_chart(
                    decision_chart_df, "Decision", "Companies"
                )
                st.altair_chart(decision_chart, use_container_width=True)
            else:
                st.info(
                    "Run the screener and set your BUY/HOLD thresholds "
                    "to display the classification breakdown."
                )

        st.subheader("Top 10 Companies by EBIT Enterprise Yield")
        if (
            not financial_chart_data.empty
            and "Ticker" in financial_chart_data.columns
            and "EBIT Enterprise Yield (%)" in financial_chart_data.columns
        ):
            top_ebit = financial_chart_data[[
                "Ticker", "EBIT Enterprise Yield (%)"
            ]].copy()
            top_ebit["EBIT Enterprise Yield (%)"] = pd.to_numeric(
                top_ebit["EBIT Enterprise Yield (%)"], errors="coerce"
            )
            top_ebit = top_ebit.dropna().sort_values(
                "EBIT Enterprise Yield (%)", ascending=False
            ).head(10)
            if not top_ebit.empty:
                top_ebit_chart = make_light_bar_chart(
                    top_ebit, "Ticker", "EBIT Enterprise Yield (%)"
                )
                st.altair_chart(top_ebit_chart, use_container_width=True)
            else:
                st.info("No EBIT Enterprise Yield values are available.")
        else:
            st.info("Retrieve financial data to display the top companies.")

        st.subheader("EBIT Yield vs. FCF Yield")
        scatter_columns = [
            "EBIT Enterprise Yield (%)", "FCF Yield (%)"
        ]
        if all(
            column in financial_chart_data.columns
            for column in scatter_columns
        ):
            scatter_data = financial_chart_data[scatter_columns].apply(
                pd.to_numeric, errors="coerce"
            ).dropna()
            if not scatter_data.empty:
                scatter_chart = alt.Chart(scatter_data).mark_circle(
                    size=85, color="#3b78b4", opacity=0.78
                ).encode(
                    x=alt.X("EBIT Enterprise Yield (%):Q", title="EBIT Enterprise Yield (%)"),
                    y=alt.Y("FCF Yield (%):Q", title="FCF Yield (%)"),
                    tooltip=[
                        alt.Tooltip("EBIT Enterprise Yield (%):Q", format=".2f"),
                        alt.Tooltip("FCF Yield (%):Q", format=".2f")
                    ]
                )
                st.altair_chart(style_light_chart(scatter_chart), use_container_width=True)
            else:
                st.info("Not enough complete data to display the scatter chart.")
        else:
            st.info("Retrieve financial data to display the yield comparison.")








# ==========================================
# BACKTESTING TAB
# ==========================================

with backtest_tab:

    st.subheader("Annual Strategy Backtesting")

    st.write(
        "Test how your historical screening strategy would have "
        "performed using annual stock selections and rebalancing."
    )

    starting_investment = st.number_input(
        "Starting Investment ($)",
        min_value=1000,
        max_value=1000000,
        value=10000,
        step=1000,
        key="annual_backtest_investment"
    )

    st.caption(
        "The strategy and SPY start with the same investment. "
        "The portfolio is rebalanced annually."
    )

    st.write("S&P 500 Benchmark: SPY")

    # ==========================================
    # RETRIEVE HISTORICAL FINANCIAL DATA
    # ==========================================

    st.divider()
    st.subheader("Historical Financial Data")

    st.write(
        "Retrieve historical financial statements for the companies "
        "selected using the company-count slider at the top of the app."
    )

    if st.button("Retrieve Historical Financial Data"):

        historical_tickers = (
            sp500["Ticker"]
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

            st.session_state.pop("historical_metrics", None)
            st.session_state.pop("annual_backtest_daily", None)
            st.session_state.pop("annual_backtest_results", None)
            st.session_state.pop("annual_backtest_selections", None)

            st.success(
                f"Retrieved historical data for "
                f"{historical_financial_data['Ticker'].nunique()} companies."
            )

            st.write(
                f"Historical reporting periods: "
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

        if "historical_metrics" not in st.session_state:

            historical_metrics = []

            for _, row in historical_data.iterrows():

                metrics = calculate_all_metrics(row.to_dict())
                metrics["Fiscal Period End"] = row["Fiscal Period End"]

                historical_metrics.append(metrics)

            st.session_state["historical_metrics"] = pd.DataFrame(
                historical_metrics
            )

        historical_metrics_df = st.session_state["historical_metrics"]

        st.success(
            f"Historical valuation metrics available for "
            f"{historical_metrics_df['Ticker'].nunique()} companies."
        )

        with st.expander("View Historical Valuation Metrics"):
            st.dataframe(
                historical_metrics_df,
                use_container_width=True
            )

    # ==========================================
    # ANNUAL HISTORICAL BACKTEST
    # ==========================================

    st.divider()
    st.subheader("Annual Historical Backtest")

    st.write(
        "The strategy screens companies at the end of each year, "
        "selects the top 10%, and rebalances the portfolio annually."
    )

    st.caption(
        "The backtest begins with the December 2023 screening. "
        "Financial statements are assumed to become available "
        "90 days after their fiscal period end."
    )

    if "historical_metrics" not in st.session_state:

        st.warning(
            "Retrieve historical financial data above before running "
            "the annual backtest."
        )

    elif not thresholds:

        st.warning(
            "Please select at least one metric in the Stock Screener."
        )

    else:

        if st.button("Run Annual Backtest"):

            try:

                annual_selections, annual_screening_results = (
                    build_annual_strategy_selections(
                        historical_metrics=st.session_state["historical_metrics"],
                        thresholds=thresholds,
                        rule=(
                            "all"
                            if rule_choice == "Pass All"
                            else "minimum"
                        ),
                        minimum_passes=minimum_passes,
                        start_year=2023,
                        top_percent=10
                    )
                )

                if not annual_selections:

                    st.error(
                        "No annual stock selections could be created. "
                        "Check the available historical financial data."
                    )

                else:

                    all_tickers = list(dict.fromkeys(
                        ticker
                        for selection in annual_selections
                        for ticker in selection["tickers"]
                    ))

                    with st.spinner("Downloading historical stock prices..."):

                        historical_prices = get_historical_prices(
                            all_tickers,
                            start_date="2024-01-01"
                        )

                    if historical_prices.empty:

                        st.error("No historical stock prices were returned.")

                    else:

                        daily_values, annual_results = (
                            calculate_annual_rebalanced_performance(
                                historical_prices=historical_prices,
                                annual_selections=annual_selections,
                                starting_investment=starting_investment
                            )
                        )

                        st.session_state["annual_backtest_daily"] = daily_values
                        st.session_state["annual_backtest_results"] = annual_results
                        st.session_state["annual_backtest_selections"] = annual_selections
                        st.session_state["annual_backtest_screening"] = annual_screening_results

                        st.success("Annual backtest completed successfully!")

            except Exception as e:

                st.error(f"Annual backtest failed: {e}")

    # ==========================================
    # DISPLAY ANNUAL STOCK SELECTIONS
    # ==========================================

    if "annual_backtest_selections" in st.session_state:

        st.subheader("Annual Stock Selections")

        for selection in st.session_state["annual_backtest_selections"]:

            screening_date = selection["screening_date"]

            with st.expander(
                f"December {screening_date.year} Selection"
            ):

                st.write(
                    f"Stocks selected: {len(selection['tickers'])}"
                )

                st.write(selection["tickers"])

                screening_data = st.session_state[
                    "annual_backtest_screening"
                ].get(screening_date)

                if screening_data is not None:

                    st.dataframe(
                        screening_data["selected"],
                        use_container_width=True
                    )

    # ==========================================
    # DISPLAY BACKTEST PERFORMANCE
    # ==========================================

    if "annual_backtest_daily" in st.session_state:

        daily_values = st.session_state["annual_backtest_daily"]
        annual_results = st.session_state["annual_backtest_results"]

        portfolio_ending = daily_values[
            "Portfolio Value ($)"
        ].iloc[-1]

        spy_ending = daily_values[
            "SPY Value ($)"
        ].iloc[-1]

        portfolio_return = (
            portfolio_ending / starting_investment - 1
        ) * 100

        spy_return = (
            spy_ending / starting_investment - 1
        ) * 100

        st.divider()
        st.subheader("Overall Performance")

        col1, col2 = st.columns(2)

        with col1:

            st.markdown("**Annual Strategy Portfolio**")

            st.metric(
                "Ending Value",
                f"${portfolio_ending:,.2f}",
                f"{portfolio_return:+.2f}%"
            )

        with col2:

            st.markdown("**SPY Benchmark**")

            st.metric(
                "Ending Value",
                f"${spy_ending:,.2f}",
                f"{spy_return:+.2f}%"
            )

        st.metric(
            "Strategy Outperformance",
            f"{portfolio_return - spy_return:+.2f} percentage points",
            f"${portfolio_ending - spy_ending:+,.2f} difference"
        )

        st.subheader("Portfolio Growth")

        portfolio_chart_data = daily_values[["Portfolio Value ($)", "SPY Value ($)"]]
        st.altair_chart(
            make_light_line_chart(portfolio_chart_data),
            use_container_width=True
        )

        st.subheader("Annual Performance Comparison")

        st.dataframe(
            annual_results.round(2),
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "The portfolio is rebalanced on the first trading day "
            "after each annual screening date. The latest year's "
            "selection may not yet have a subsequent trading day."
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
            # ANNUAL HISTORICAL PERFORMANCE COMPARISON
            # ==========================================

            st.divider()

            st.header("Annual Historical Performance Comparison")

            st.write(
                "Compare Strategy A and Strategy B using historical "
                "financial information and annual portfolio rebalancing."
            )

            comparison_investment = st.number_input(
                "Starting Investment ($)",
                min_value=1000,
                max_value=1000000,
                value=10000,
                step=1000,
                key="annual_comparison_investment"
            )

            st.caption(
                "Both strategies begin with the December 2023 screening. "
                "Each portfolio selects its own top 10% and rebalances annually."
            )

            if "historical_metrics" not in st.session_state:

                st.warning(
                    "Please retrieve historical financial data in the "
                    "Backtesting tab before running this comparison."
                )

            else:

                if st.button(
                    "Run Annual Strategy Comparison",
                    key="run_annual_strategy_comparison"
                ):

                    try:

                        historical_metrics = st.session_state[
                            "historical_metrics"
                        ]

                        # Build Strategy A historical selections
                        annual_selections_a, screening_history_a = (
                            build_annual_strategy_selections(
                                historical_metrics=historical_metrics,
                                thresholds=thresholds_a,
                                rule=(
                                    "all"
                                    if rule_a == "Pass All"
                                    else "minimum"
                                ),
                                minimum_passes=minimum_a,
                                start_year=2023,
                                top_percent=10
                            )
                        )

                        # Build Strategy B historical selections
                        annual_selections_b, screening_history_b = (
                            build_annual_strategy_selections(
                                historical_metrics=historical_metrics,
                                thresholds=thresholds_b,
                                rule=(
                                    "all"
                                    if rule_b == "Pass All"
                                    else "minimum"
                                ),
                                minimum_passes=minimum_b,
                                start_year=2023,
                                top_percent=10
                            )
                        )

                        if not annual_selections_a or not annual_selections_b:

                            st.error(
                                "One or both strategies did not produce "
                                "any annual stock selections. Check the "
                                "screening requirements and historical data."
                            )

                        else:

                            # Combine tickers from both strategies
                            all_comparison_tickers = list(dict.fromkeys(
                                [
                                    ticker
                                    for selection in annual_selections_a
                                    for ticker in selection["tickers"]
                                ]
                                +
                                [
                                    ticker
                                    for selection in annual_selections_b
                                    for ticker in selection["tickers"]
                                ]
                            ))

                            with st.spinner(
                                "Downloading historical prices and calculating performance..."
                            ):

                                comparison_prices = get_historical_prices(
                                    all_comparison_tickers,
                                    start_date="2024-01-01"
                                )

                                if comparison_prices.empty:

                                    st.error(
                                        "No historical price data was returned."
                                    )

                                else:

                                    # Calculate Strategy A
                                    daily_a, annual_a = (
                                        calculate_annual_rebalanced_performance(
                                            historical_prices=comparison_prices,
                                            annual_selections=annual_selections_a,
                                            starting_investment=comparison_investment
                                        )
                                    )

                                    # Calculate Strategy B
                                    daily_b, annual_b = (
                                        calculate_annual_rebalanced_performance(
                                            historical_prices=comparison_prices,
                                            annual_selections=annual_selections_b,
                                            starting_investment=comparison_investment
                                        )
                                    )

                                    # Save results
                                    st.session_state[
                                        "comparison_annual_daily_a"
                                    ] = daily_a

                                    st.session_state[
                                        "comparison_annual_daily_b"
                                    ] = daily_b

                                    st.session_state[
                                        "comparison_annual_results_a"
                                    ] = annual_a

                                    st.session_state[
                                        "comparison_annual_results_b"
                                    ] = annual_b

                                    st.session_state[
                                        "comparison_annual_selections_a"
                                    ] = annual_selections_a

                                    st.session_state[
                                        "comparison_annual_selections_b"
                                    ] = annual_selections_b

                                    st.session_state[
                                        "comparison_annual_screening_a"
                                    ] = screening_history_a

                                    st.session_state[
                                        "comparison_annual_screening_b"
                                    ] = screening_history_b

                                    st.success(
                                        "Annual strategy comparison completed!"
                                    )

                    except Exception as e:

                        st.error(
                            f"Annual strategy comparison failed: {e}"
                        )

            # ==========================================
            # DISPLAY ANNUAL STOCK SELECTIONS
            # ==========================================

            if "comparison_annual_selections_a" in st.session_state:

                st.divider()
                st.subheader("Annual Stock Selections")

                selection_col1, selection_col2 = st.columns(2)

                with selection_col1:

                    st.markdown("**Strategy A**")

                    for selection in st.session_state[
                        "comparison_annual_selections_a"
                    ]:

                        year = selection["screening_date"].year

                        with st.expander(f"Strategy A - {year}"):

                            st.write(
                                f"Selected companies: "
                                f"{len(selection['tickers'])}"
                            )

                            st.write(selection["tickers"])

                            historical_result = st.session_state[
                                "comparison_annual_screening_a"
                            ].get(selection["screening_date"])

                            if historical_result is not None:

                                st.dataframe(
                                    historical_result["selected"],
                                    use_container_width=True
                                )

                with selection_col2:

                    st.markdown("**Strategy B**")

                    for selection in st.session_state[
                        "comparison_annual_selections_b"
                    ]:

                        year = selection["screening_date"].year

                        with st.expander(f"Strategy B - {year}"):

                            st.write(
                                f"Selected companies: "
                                f"{len(selection['tickers'])}"
                            )

                            st.write(selection["tickers"])

                            historical_result = st.session_state[
                                "comparison_annual_screening_b"
                            ].get(selection["screening_date"])

                            if historical_result is not None:

                                st.dataframe(
                                    historical_result["selected"],
                                    use_container_width=True
                                )

            # ==========================================
            # DISPLAY ANNUAL PERFORMANCE
            # ==========================================

            if "comparison_annual_daily_a" in st.session_state:

                daily_a = st.session_state["comparison_annual_daily_a"]
                daily_b = st.session_state["comparison_annual_daily_b"]

                annual_a = st.session_state["comparison_annual_results_a"]
                annual_b = st.session_state["comparison_annual_results_b"]

                st.divider()
                st.header("Portfolio Growth Comparison")

                # Align both portfolios and the SPY benchmark
                comparison_chart = pd.DataFrame({
                    "Strategy A": daily_a["Portfolio Value ($)"],
                    "Strategy B": daily_b["Portfolio Value ($)"],
                    "SPY": daily_a["SPY Value ($)"]
                }).ffill()

                st.altair_chart(
                    make_light_line_chart(comparison_chart),
                    use_container_width=True
                )

                # Calculate performance statistics
                def get_annual_comparison_metrics(daily_data):

                    values = daily_data["Portfolio Value ($)"]

                    starting_value = comparison_investment
                    ending_value = values.iloc[-1]

                    total_return = (
                        ending_value / starting_value - 1
                    ) * 100

                    days = (
                        values.index[-1] - values.index[0]
                    ).days

                    if days > 0 and ending_value > 0:

                        cagr = (
                            (ending_value / starting_value)
                            ** (365.25 / days) - 1
                        ) * 100

                    else:

                        cagr = 0

                    return total_return, cagr, ending_value

                a_return, a_cagr, a_ending = (
                    get_annual_comparison_metrics(daily_a)
                )

                b_return, b_cagr, b_ending = (
                    get_annual_comparison_metrics(daily_b)
                )

                spy_values = daily_a["SPY Value ($)"]

                spy_ending = spy_values.iloc[-1]

                spy_return = (
                    spy_ending / comparison_investment - 1
                ) * 100

                spy_days = (
                    spy_values.index[-1] - spy_values.index[0]
                ).days

                if spy_days > 0 and spy_ending > 0:

                    spy_cagr = (
                        (spy_ending / comparison_investment)
                        ** (365.25 / spy_days) - 1
                    ) * 100

                else:

                    spy_cagr = 0

                st.subheader("Overall Performance")

                performance_summary = pd.DataFrame({
                    "Measurement": [
                        "Total Return (%)",
                        "CAGR (%)",
                        "Ending Portfolio Value ($)",
                        "Outperformance vs SPY (percentage points)"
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
                    performance_summary.round(2),
                    use_container_width=True,
                    hide_index=True
                )

                # Annual performance tables
                st.divider()
                st.subheader("Annual Performance")

                annual_col1, annual_col2 = st.columns(2)

                with annual_col1:

                    st.markdown("**Strategy A**")

                    st.dataframe(
                        annual_a.round(2),
                        use_container_width=True,
                        hide_index=True
                    )

                with annual_col2:

                    st.markdown("**Strategy B**")

                    st.dataframe(
                        annual_b.round(2),
                        use_container_width=True,
                        hide_index=True
                    )

                st.caption(
                    "Each strategy independently selects its top 10% "
                    "of passing companies using historical valuation metrics. "
                    "Portfolios are rebalanced on the first trading day "
                    "after each annual screening date."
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







































































































