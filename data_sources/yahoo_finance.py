
import yfinance as yf
import pandas as pd


def get_company_data(ticker_symbol):
    """
    Retrieve financial information for one company
    using Yahoo Finance.
    """

    try:
        stock = yf.Ticker(ticker_symbol)

        # Retrieve financial statements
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

        
# Income statement
revenue = get_value(income_statement, ["Total Revenue"])

ebit = get_value(
    income_statement,
    ["EBIT", "Operating Income"]
)

gross_profit = get_value(
    income_statement,
    ["Gross Profit"]
)

net_income = get_value(
    income_statement,
    ["Net Income", "Net Income Common Stockholders"]
)

# EBITDA: use reported EBITDA where available
ebitda = get_value(income_statement, ["EBITDA"])

if ebitda is None:
    depreciation = get_value(
        cash_flow,
        [
            "Depreciation And Amortization",
            "Depreciation Amortization Depletion"
        ]
    )

    if ebit is not None and depreciation is not None:
        ebitda = ebit + depreciation

        # Balance sheet
        total_debt = get_value(
            balance_sheet,
            ["Total Debt", "Long Term Debt"]
        )     
        shareholders_equity = get_value(
    balance_sheet,
    [
        "Stockholders Equity",
        "Total Stockholder Equity",
        "Common Stock Equity"
    ]
)
        cash = get_value(
            balance_sheet,
            [
                "Cash And Cash Equivalents",
                "Cash Cash Equivalents And Short Term Investments"
            ]
        )

        # Cash flow
        free_cash_flow = get_value(
            cash_flow,
            ["Free Cash Flow"]
        )

        # Market capitalization
        
        # Market capitalization
        market_cap = None
        market_cap_error = None

        # First attempt: Yahoo Finance fast_info
        try:
            fast_info = stock.fast_info
            market_cap = fast_info["market_cap"]
        except Exception as error:
            market_cap_error = str(error)

        # Second attempt: regular company information
        if market_cap is None:
            try:
                info = stock.info
                market_cap = info.get("marketCap")
            except Exception as error:
                market_cap_error = str(error)

        # Final fallback: shares multiplied by share price
        if market_cap is None:
            try:
                fast_info = stock.fast_info
                shares = fast_info["shares"]
                last_price = fast_info["last_price"]

                if shares is not None and last_price is not None:
                    market_cap = shares * last_price

            except Exception as error:
                market_cap_error = str(error)



        # Try fast_info if market cap is missing
        if market_cap is None:
            try:
                fast_info = stock.fast_info
                market_cap = fast_info.get("market_cap")
            except Exception:
                market_cap = None

        # Final fallback: shares multiplied by share price
        if market_cap is None:
            try:
                fast_info = stock.fast_info
                shares = fast_info.get("shares")
                last_price = fast_info.get("last_price")

                if shares is not None and last_price is not None:
                    market_cap = shares * last_price

            except Exception:
                market_cap = None

        # Enterprise value
        enterprise_value = None

        if market_cap is not None and total_debt is not None:
            enterprise_value = (
                market_cap + total_debt - (cash or 0)
            )

        

# Return company information
return {
    "Ticker": ticker_symbol,
    "Company": info.get("longName"),
    "Revenue": revenue,
    "EBIT": ebit,
    "Gross Profit": gross_profit,
    "Free Cash Flow": free_cash_flow,
    "Net Income": net_income,
    "EBITDA": ebitda,
    "Shareholders' Equity": shareholders_equity,
    "Total Debt": total_debt,
    "Cash": cash,
    "Market Cap": market_cap,
    "Enterprise Value": enterprise_value
}

except Exception as error:
    print(f"Error retrieving {ticker_symbol}: {error}")

    return {
        "Ticker": ticker_symbol,
        "Company": None,
        "Revenue": None,
        "EBIT": None,
        "Gross Profit": None,
        "Free Cash Flow": None,
        "Net Income": None,
        "EBITDA": None,
        "Shareholders' Equity": None,
        "Total Debt": None,
        "Cash": None,
        "Market Cap": None,
        "Enterprise Value": None
    }
