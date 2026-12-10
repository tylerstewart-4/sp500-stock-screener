import yfinance as yf
import pandas as pd


def get_historical_prices(tickers, years=5, start_date=None):
    """
    Download historical adjusted closing prices for selected
    stocks and SPY.
    """

    all_tickers = list(dict.fromkeys(tickers))

    if "SPY" not in all_tickers:
        all_tickers.append("SPY")

    download_settings = {
        "tickers": all_tickers,
        "auto_adjust": True,
        "progress": False
    }

    if start_date is not None:
        download_settings["start"] = start_date
    else:
        download_settings["period"] = f"{years}y"

    price_data = yf.download(**download_settings)

    if price_data.empty:
        return pd.DataFrame()

    if isinstance(price_data.columns, pd.MultiIndex):
        prices = price_data["Close"]
    else:
        prices = price_data[["Close"]]
        prices.columns = all_tickers

    prices = prices.dropna(axis=1, how="all")
    prices = prices.sort_index()

    return prices
