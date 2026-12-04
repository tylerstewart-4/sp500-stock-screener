
import pandas as pd
import math


def select_top_companies(screening_results, top_percent=10):
    """
    Rank all S&P 500 companies using screening results
    and select the top percentage.

    Ranking priority:
    1. Most metrics passed
    2. Fewest metrics failed
    3. Fewest missing metrics
    4. Ticker as a consistent final tie-breaker
    """

    if screening_results.empty:
        return pd.DataFrame()

    ranked = screening_results.copy()

    if "Metrics Passed" not in ranked.columns:
        raise ValueError("Metrics Passed column is missing.")

    # Calculate how many companies to select
    selection_count = max(
        1,
        math.ceil(len(ranked) * (top_percent / 100))
    )

    # Rank companies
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

    # Add rankings
    ranked["Rank"] = range(1, len(ranked) + 1)

    ranked["Selected"] = (
        ranked["Rank"] <= selection_count
    )

    return ranked

def calculate_portfolio_performance(
    historical_prices,
    selected_tickers,
    starting_investment=10000
):
    """
    Calculate equal-weighted portfolio performance
    and compare it against SPY.

    Assumes an initial equal investment in each stock,
    with no subsequent rebalancing.
    """

    if historical_prices.empty:
        raise ValueError("Historical price data is empty.")

    if starting_investment < 1000 or starting_investment > 1000000:
        raise ValueError("Investment must be between $1,000 and $1,000,000.")

    # Remove duplicate tickers
    selected_tickers = list(dict.fromkeys(selected_tickers))

    # Check that all selected stocks and SPY are available
    required_tickers = selected_tickers + ["SPY"]

    missing_tickers = [
        ticker for ticker in required_tickers
        if ticker not in historical_prices.columns
    ]

    if missing_tickers:
        raise ValueError(
            f"Missing historical data for: {missing_tickers}"
        )

    # Use dates where all selected stocks and SPY have prices
    prices = historical_prices[required_tickers].dropna()

    if prices.empty:
        raise ValueError("No common historical price dates available.")

    if len(prices) < 2:
        raise ValueError("Not enough historical prices to calculate returns.")

    # Get starting prices
    initial_prices = prices.iloc[0]

    if (initial_prices <= 0).any():
        raise ValueError("Starting prices must be positive.")

    # Calculate equal-weighted portfolio value
    stock_values = (
        prices[selected_tickers]
        .div(initial_prices[selected_tickers])
        * (starting_investment / len(selected_tickers))
    )

    portfolio_value = stock_values.sum(axis=1)

    # Calculate SPY value using the same starting investment
    spy_value = (
        prices["SPY"]
        / initial_prices["SPY"]
        * starting_investment
    )

    # Combine results
    daily_values = pd.DataFrame({
        "Portfolio Value ($)": portfolio_value,
        "SPY Value ($)": spy_value
    })

    # Calculate annual performance using each year's final trading day
    annual_values = daily_values.groupby(
        daily_values.index.year
    ).last()

    annual_returns = annual_values.pct_change()

    # Calculate the first year's return from the initial investment
    annual_returns.iloc[0] = (
        annual_values.iloc[0] / starting_investment
    ) - 1

    # Build annual results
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
    Calculate individual stock performance within
    an equally weighted portfolio.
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

        ending_value = (
            allocation * ending_price / starting_price
        )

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

