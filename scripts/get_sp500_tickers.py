import pandas as pd


def get_sp500_tickers():
    url = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"

    table = pd.read_html(url)[0]

    tickers = table[["Symbol", "Security", "GICS Sector"]]

    tickers.to_csv("data/sp500_tickers.csv", index=False)

    print(f"Saved {len(tickers)} S&P 500 companies.")


if __name__ == "__main__":
    get_sp500_tickers()
