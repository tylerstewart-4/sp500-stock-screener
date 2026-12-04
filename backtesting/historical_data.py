
import yfinance as yf
import pandas as pd


def get_historical_prices(tickers, years=5):
    """
    Download historical adjusted closing prices
    for selected stocks and the SPY benchmark.
    """

    # Add SPY to the ticker list
    all_tickers = list(tickers)

    if "SPY" not in all_tickers:
        all_tickers.append("SPY")

    # Download historical prices
    price_data = yf.download(
        all_tickers,
        period=f"{years}y",
        auto_adjust=True,
        progress=False
    )

    if price_data.empty:
        return pd.DataFrame()

    # Extract adjusted closing prices
    if isinstance(price_data.columns, pd.MultiIndex):

        prices = price_data["Close"]

    else:

        prices = price_data[["Close"]]

        prices.columns = all_tickers

    # Remove tickers with no price data
    prices = prices.dropna(axis=1, how="all")

    # Sort by date
    prices = prices.sort_index()

    return prices
