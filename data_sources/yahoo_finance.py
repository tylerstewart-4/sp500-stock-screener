
import yfinance as yf
import pandas as pd


def get_company_data(ticker_symbol):
    """
    Retrieve financial information for one company
    using Yahoo Finance.
    """

    try:
        stock = yf.Ticker(ticker_symbol)

        # Retrieve company financial statements
        income_statement = stock.income_stmt
        balance_sheet = stock.balance_sheet
        cash_flow = stock.cashflow

        # Retrieve company information
        info = stock.info

        def get_value(statement, possible_names):
            """Find the first available financial statement value."""

            if statement is None or statement.empty:
                return None

            for name in possible_names:
                if name in statement.index:
                    values = statement.loc[name].dropna()

                    if not values.empty:
                        return float(values.iloc[0])

            return None

        # Income statement information
        revenue = get_value(
            income_statement,
            ["Total Revenue"]
        )

        ebit = get_value(
            income_statement,
            ["EBIT", "Operating Income"]
        )

        gross_profit = get_value(
            income_statement,
            ["Gross Profit"]
        )

        # Balance sheet information
        total_debt = get_value(
            balance_sheet,
            ["Total Debt", "Long Term Debt"]
        )

        cash = get_value(
            balance_sheet,
            [
                "Cash And Cash Equivalents",
                "Cash Cash Equivalents And Short Term Investments"
            ]
        )

        # Cash flow information
        free_cash_flow = get_value(
            cash_flow,
            ["Free Cash Flow"]
        )

        
        # Market information
market_cap = info.get("marketCap")

# Try Yahoo Finance fast_info if market cap is missing
if market_cap is None:
    try:
        fast_info = stock.fast_info
        market_cap = fast_info.get("market_cap")
    except Exception:
        market_cap = None

# Final fallback: calculate market cap
if market_cap is None:
    try:
        fast_info = stock.fast_info
        shares = fast_info.get("shares")
        last_price = fast_info.get("last_price")

        if shares is not None and last_price is not None:
            market_cap = shares * last_price
    except Exception:
        market_cap = None
        # Calculate enterprise value
        enterprise_value = None

        if market_cap is not None and total_debt is not None:
            enterprise_value = (
                market_cap + total_debt - (cash or 0)
            )

        # Return all information in one dictionary
        company_data = {
            "Ticker": ticker_symbol,
            "Company": info.get("longName"),
            "Revenue": revenue,
            "EBIT": ebit,
            "Gross Profit": gross_profit,
            "Free Cash Flow": free_cash_flow,
            "Total Debt": total_debt,
            "Cash": cash,
            "Market Cap": market_cap,
            "Enterprise Value": enterprise_value
        }

        return company_data

    except Exception as error:
        print(f"Error retrieving {ticker_symbol}: {error}")
        return {
            "Ticker": ticker_symbol,
            "Company": None,
            "Revenue": None,
            "EBIT": None,
            "Gross Profit": None,
            "Free Cash Flow": None,
            "Total Debt": None,
            "Cash": None,
            "Market Cap": None,
            "Enterprise Value": None
        }


def get_multiple_companies(tickers):
    """
    Retrieve financial information for multiple companies.
    """

    results = []

    for ticker in tickers:
        company_data = get_company_data(ticker)
        results.append(company_data)

    return pd.DataFrame(results)

