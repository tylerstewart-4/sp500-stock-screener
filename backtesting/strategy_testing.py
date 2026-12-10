
import pandas as pd
import math
from screening.strategy_builder import screen_companies


def select_top_companies(screening_results, top_percent=10):
    if screening_results.empty:
        return pd.DataFrame()

    ranked = screening_results.copy()

    if "Metrics Passed" not in ranked.columns:
        raise ValueError("Metrics Passed column is missing.")

    selection_count = max(
        1,
        math.ceil(len(ranked) * (top_percent / 100))
    )

    ranked = ranked.sort_values(
        by=[
            "Metrics Passed",
            "Metrics Failed",
            "Metrics Missing",
            "Ticker"
        ],
        ascending=[False, True, True, True],
        na_position="last",
        kind="stable"
    ).reset_index(drop=True)

    ranked["Rank"] = range(1, len(ranked) + 1)
    ranked["Selected"] = ranked["Rank"] <= selection_count

    return ranked


def rank_strategy_companies(screening_results, thresholds, top_percent=10):
    """
    Rank companies that passed a strategy using the actual
    selected metric values. Higher ranking scores are better.
    """

    if screening_results.empty:
        return pd.DataFrame()

    ranked = screening_results[
        screening_results["Strategy Result"] == "PASS"
    ].copy()

    if ranked.empty:
        return ranked

    scores = []

    for metric in thresholds:

        if metric not in ranked.columns:
            continue

        values = pd.to_numeric(ranked[metric], errors="coerce")

        # Lower debt-to-EBITDA is better.
        ascending = metric != "Debt-to-EBITDA (x)"

        metric_score = values.rank(
            pct=True,
            ascending=ascending
        )

        scores.append(metric_score)

    if scores:
        ranked["Ranking Score"] = pd.concat(
            scores,
            axis=1
        ).mean(axis=1)
    else:
        ranked["Ranking Score"] = 0

    ranked = ranked.sort_values(
        by=["Ranking Score", "Ticker"],
        ascending=[False, True],
        na_position="last"
    ).reset_index(drop=True)

    selection_count = max(
        1,
        math.ceil(len(ranked) * (top_percent / 100))
    )

    ranked["Rank"] = range(1, len(ranked) + 1)
    ranked["Selected"] = ranked["Rank"] <= selection_count

    return ranked


def calculate_portfolio_performance(
    historical_prices,
    selected_tickers,
    starting_investment=10000
):
    """
    Original equal-weighted buy-and-hold calculation.
    """

    if historical_prices.empty:
        raise ValueError("Historical price data is empty.")

    if not selected_tickers:
        raise ValueError("No companies were selected.")

    if starting_investment < 1000 or starting_investment > 1000000:
        raise ValueError("Investment must be between $1,000 and $1,000,000.")

    selected_tickers = list(dict.fromkeys(selected_tickers))
    required_tickers = selected_tickers + ["SPY"]

    missing_tickers = [
        ticker for ticker in required_tickers
        if ticker not in historical_prices.columns
    ]

    if missing_tickers:
        raise ValueError(f"Missing historical data for: {missing_tickers}")

    prices = historical_prices[required_tickers].dropna()

    if len(prices) < 2:
        raise ValueError("Not enough common historical price dates.")

    initial_prices = prices.iloc[0]

    if (initial_prices <= 0).any():
        raise ValueError("Starting prices must be positive.")

    stock_values = (
        prices[selected_tickers]
        .div(initial_prices[selected_tickers])
        * (starting_investment / len(selected_tickers))
    )

    portfolio_value = stock_values.sum(axis=1)

    spy_value = (
        prices["SPY"] / initial_prices["SPY"]
        * starting_investment
    )

    daily_values = pd.DataFrame({
        "Portfolio Value ($)": portfolio_value,
        "SPY Value ($)": spy_value
    })

    annual_values = daily_values.groupby(
        daily_values.index.year
    ).last()

    annual_returns = annual_values.pct_change()

    annual_returns.iloc[0] = (
        annual_values.iloc[0] / starting_investment
    ) - 1

    annual_results = pd.DataFrame({
        "Year": annual_values.index,
        "Portfolio Ending Value ($)": annual_values["Portfolio Value ($)"].values,
        "Portfolio Return (%)": annual_returns["Portfolio Value ($)"].values * 100,
        "SPY Ending Value ($)": annual_values["SPY Value ($)"].values,
        "SPY Return (%)": annual_returns["SPY Value ($)"].values * 100
    })

    annual_results["Difference ($)"] = (
        annual_results["Portfolio Ending Value ($)"]
        - annual_results["SPY Ending Value ($)"]
    )

    annual_results["Outperformance (%)"] = (
        annual_results["Portfolio Return (%)"]
        - annual_results["SPY Return (%)"]
    )

    return daily_values, annual_results


def calculate_annual_rebalanced_performance(
    historical_prices,
    annual_selections,
    starting_investment=10000
):
    """
    Simulate a portfolio that selects a new equal-weighted group
    of stocks at each annual screening date.

    Each selection is invested on the first trading day AFTER
    its screening date. Existing holdings are valued on that day
    before the portfolio is rebalanced.
    """

    if historical_prices.empty:
        raise ValueError("Historical price data is empty.")

    if "SPY" not in historical_prices.columns:
        raise ValueError("SPY benchmark data is missing.")

    if not annual_selections:
        raise ValueError("No annual stock selections were provided.")

    prices = historical_prices.copy()
    prices.index = pd.to_datetime(prices.index)
    prices = prices.sort_index().ffill()

    # Identify the first trading date after each screening date.
    rebalance_events = {}

    for selection in annual_selections:

        screening_date = pd.Timestamp(selection["screening_date"])
        tickers = list(dict.fromkeys(selection["tickers"]))

        eligible_dates = prices.index[prices.index > screening_date]

        if len(eligible_dates) == 0:
            continue

        execution_date = eligible_dates[0]

        available_tickers = [
            ticker for ticker in tickers
            if ticker in prices.columns
            and pd.notna(prices.loc[execution_date, ticker])
            and prices.loc[execution_date, ticker] > 0
        ]

        if available_tickers:
            rebalance_events[execution_date] = available_tickers

    if not rebalance_events:
        raise ValueError("No valid annual portfolio selections were available.")

    first_execution_date = min(rebalance_events.keys())

    prices = prices.loc[first_execution_date:].copy()
    prices = prices[prices["SPY"].notna()]

    if prices.empty:
        raise ValueError("No usable price data after the first screening date.")

    holdings = {}
    daily_results = []

    spy_starting_price = prices.iloc[0]["SPY"]

    if spy_starting_price <= 0:
        raise ValueError("Invalid starting SPY price.")

    spy_shares = starting_investment / spy_starting_price

    for date, price_row in prices.iterrows():

        # Rebalance on the first trading day after each screening date.
        if date in rebalance_events:

            if holdings:
                portfolio_value = sum(
                    shares * price_row[ticker]
                    for ticker, shares in holdings.items()
                    if pd.notna(price_row.get(ticker))
                )
            else:
                portfolio_value = starting_investment

            new_tickers = rebalance_events[date]

            valid_tickers = [
                ticker for ticker in new_tickers
                if pd.notna(price_row.get(ticker))
                and price_row[ticker] > 0
            ]

            if valid_tickers:

                allocation = portfolio_value / len(valid_tickers)

                holdings = {
                    ticker: allocation / price_row[ticker]
                    for ticker in valid_tickers
                }

        if not holdings:
            continue

        current_value = sum(
            shares * price_row[ticker]
            for ticker, shares in holdings.items()
            if pd.notna(price_row.get(ticker))
        )

        spy_value = spy_shares * price_row["SPY"]

        daily_results.append({
            "Date": date,
            "Portfolio Value ($)": current_value,
            "SPY Value ($)": spy_value
        })

    daily_values = pd.DataFrame(daily_results).set_index("Date")

    if len(daily_values) < 2:
        raise ValueError("Not enough price data to calculate performance.")

    annual_values = daily_values.groupby(
        daily_values.index.year
    ).last()

    annual_returns = annual_values.pct_change()

    annual_returns.iloc[0] = (
        annual_values.iloc[0] / starting_investment
    ) - 1

    annual_results = pd.DataFrame({
        "Year": annual_values.index,
        "Portfolio Ending Value ($)": annual_values["Portfolio Value ($)"].values,
        "Portfolio Return (%)": annual_returns["Portfolio Value ($)"].values * 100,
        "SPY Ending Value ($)": annual_values["SPY Value ($)"].values,
        "SPY Return (%)": annual_returns["SPY Value ($)"].values * 100
    })

    annual_results["Difference ($)"] = (
        annual_results["Portfolio Ending Value ($)"]
        - annual_results["SPY Ending Value ($)"]
    )

    annual_results["Outperformance (%)"] = (
        annual_results["Portfolio Return (%)"]
        - annual_results["SPY Return (%)"]
    )

    return daily_values, annual_results


def calculate_individual_stock_performance(
    historical_prices,
    selected_tickers,
    starting_investment=10000
):
    """
    Original individual stock buy-and-hold performance calculation.
    """

    selected_tickers = list(dict.fromkeys(selected_tickers))
    required_tickers = selected_tickers + ["SPY"]

    prices = historical_prices[required_tickers].dropna()

    if prices.empty or len(prices) < 2:
        raise ValueError("Not enough common historical price data.")

    initial_prices = prices.iloc[0]
    final_prices = prices.iloc[-1]

    allocation = starting_investment / len(selected_tickers)

    results = []

    for ticker in selected_tickers:

        starting_price = initial_prices[ticker]
        ending_price = final_prices[ticker]

        if starting_price <= 0:
            continue

        ending_value = allocation * ending_price / starting_price
        profit_loss = ending_value - allocation

        stock_return = (
            ending_price / starting_price - 1
        ) * 100

        contribution = (
            profit_loss / starting_investment
        ) * 100

        results.append({
            "Ticker": ticker,
            "Starting Allocation ($)": allocation,
            "Starting Price ($)": starting_price,
            "Ending Price ($)": ending_price,
            "Ending Value ($)": ending_value,
            "Profit/Loss ($)": profit_loss,
            "Return (%)": stock_return,
            "Portfolio Contribution (%)": contribution
        })

    results_df = pd.DataFrame(results)

    return results_df.sort_values(
        by="Return (%)",
        ascending=False
    ).reset_index(drop=True)
    
from screening.strategy_builder import screen_companies


def build_annual_strategy_selections(
    historical_metrics,
    thresholds,
    rule="all",
    minimum_passes=None,
    start_year=2023,
    top_percent=10
):
    """
    Build annual stock selections using only financial information
    assumed to have been available by each December screening date.
    """

    if historical_metrics.empty:
        raise ValueError("Historical financial metrics are empty.")

    if not thresholds:
        raise ValueError("No screening metrics were selected.")

    data = historical_metrics.copy()

    data["Fiscal Period End"] = pd.to_datetime(
        data["Fiscal Period End"]
    )

    data["Available Date"] = (
        data["Fiscal Period End"] + pd.Timedelta(days=90)
    )

    current_date = pd.Timestamp.today().normalize()

    annual_selections = []
    annual_screening_results = {}

    for year in range(start_year, current_date.year + 1):

        screening_date = (
            current_date
            if year == current_date.year
            else pd.Timestamp(year, 12, 31)
        )

        historical_companies = []

        for ticker, company_history in data.groupby("Ticker"):

            available_data = company_history[
                company_history["Available Date"] <= screening_date
            ]

            if available_data.empty:
                continue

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
            continue

        screening_results = screen_companies(
            historical_companies,
            thresholds,
            rule=rule,
            minimum_passes=minimum_passes
        )

        ranked_results = rank_strategy_companies(
            screening_results,
            thresholds,
            top_percent=top_percent
        )

        selected = ranked_results[
            ranked_results["Selected"]
        ]

        selected_tickers = (
            selected["Ticker"].dropna().tolist()
        )

        annual_screening_results[screening_date] = {
            "screening": screening_results,
            "ranked": ranked_results,
            "selected": selected
        }

        if selected_tickers:
            annual_selections.append({
                "screening_date": screening_date,
                "tickers": selected_tickers
            })

    return annual_selections, annual_screening_results


