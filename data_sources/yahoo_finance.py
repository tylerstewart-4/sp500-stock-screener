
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

        net_income = get_value(
            income_statement,
            ["Net Income", "Net Income Common Stockholders"]
        )

        # EBITDA
        ebitda = get_value(
            income_statement,
            ["EBITDA"]
        )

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
        market_cap = None

        # First attempt: Yahoo Finance fast_info
        try:
            fast_info = stock.fast_info
            market_cap = fast_info["market_cap"]
        except Exception:
            market_cap = None

        # Second attempt: regular company information
        if market_cap is None:
            try:
                market_cap = info.get("marketCap")
            except Exception:
                market_cap = None

        # Final fallback: shares multiplied by share price
        if market_cap is None:
            try:
                fast_info = stock.fast_info
                shares = fast_info["shares"]
                last_price = fast_info["last_price"]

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


def get_multiple_companies(tickers):
    """Retrieve financial information for multiple companies."""

    results = []

    for ticker in tickers:
        company_data = get_company_data(ticker)
        results.append(company_data)

    return pd.DataFrame(results)

def get_historical_company_data(ticker_symbol):
    """
    Retrieve available annual financial statement data for a company.

    Also attempts to estimate historical market capitalization and
    enterprise value using historical share prices and share counts.
    """

    try:
        stock = yf.Ticker(ticker_symbol)

        # Retrieve annual financial statements
        income_statement = stock.income_stmt
        balance_sheet = stock.balance_sheet
        cash_flow = stock.cashflow

        if income_statement is None or income_statement.empty:
            return pd.DataFrame()

        def get_value(statement, possible_names, period_date):
            """Retrieve a financial value for a specific reporting date."""

            if statement is None or statement.empty:
                return None

            matching_column = None

            for column in statement.columns:
                if pd.Timestamp(column).normalize() == period_date:
                    matching_column = column
                    break

            if matching_column is None:
                return None

            for name in possible_names:

                if name in statement.index:

                    value = statement.loc[name, matching_column]

                    if pd.notna(value):
                        return float(value)

            return None

        # Identify available annual reporting dates
        period_dates = sorted(
            pd.Timestamp(date).normalize()
            for date in income_statement.columns
        )

        if not period_dates:
            return pd.DataFrame()

        # Retrieve historical share counts
        historical_shares = None

        try:
            historical_shares = stock.get_shares_full(
                start=(min(period_dates) - pd.Timedelta(days=30)).strftime("%Y-%m-%d"),
                end=(max(period_dates) + pd.Timedelta(days=2)).strftime("%Y-%m-%d")
            )

            if historical_shares is not None and not historical_shares.empty:
                historical_shares.index = pd.DatetimeIndex(
                    historical_shares.index
                )

                if historical_shares.index.tz is not None:
                    historical_shares.index = (
                        historical_shares.index.tz_localize(None)
                    )

                historical_shares.index = (
                    historical_shares.index.normalize()
                )

                historical_shares = historical_shares.sort_index()

        except Exception:
            historical_shares = None

        # Retrieve historical stock prices
        historical_prices = pd.DataFrame()

        try:
            historical_prices = stock.history(
                start=(min(period_dates) - pd.Timedelta(days=10)).strftime("%Y-%m-%d"),
                end=(max(period_dates) + pd.Timedelta(days=2)).strftime("%Y-%m-%d"),
                auto_adjust=False
            )

            if not historical_prices.empty:

                historical_prices.index = pd.DatetimeIndex(
                    historical_prices.index
                )

                if historical_prices.index.tz is not None:
                    historical_prices.index = (
                        historical_prices.index.tz_localize(None)
                    )

                historical_prices.index = (
                    historical_prices.index.normalize()
                )

                historical_prices = historical_prices.sort_index()

        except Exception:
            historical_prices = pd.DataFrame()

        results = []

        for period_date in period_dates:

            # Income statement
            revenue = get_value(
            income_statement,
            ["Total Revenue", "Operating Revenue"],
            period_date
            )
            ebit = get_value(
                income_statement,
                ["EBIT", "Operating Income"],
                period_date
            )

            gross_profit = get_value(
                income_statement,
                ["Gross Profit"],
                period_date
            )

            net_income = get_value(
                income_statement,
                ["Net Income", "Net Income Common Stockholders"],
                period_date
            )

            ebitda = get_value(
                income_statement,
                ["EBITDA"],
                period_date
            )

            # Balance sheet
            total_debt = get_value(
                balance_sheet,
                ["Total Debt", "Long Term Debt"],
                period_date
            )

            shareholders_equity = get_value(
                balance_sheet,
                [
                    "Stockholders Equity",
                    "Total Stockholder Equity",
                    "Common Stock Equity"
                ],
                period_date
            )

            cash = get_value(
                balance_sheet,
                [
                    "Cash And Cash Equivalents",
                    "Cash Cash Equivalents And Short Term Investments"
                ],
                period_date
            )

            # Cash flow statement
            free_cash_flow = get_value(
                cash_flow,
                ["Free Cash Flow"],
                period_date
            )

            depreciation = get_value(
                cash_flow,
                [
                    "Depreciation And Amortization",
                    "Depreciation Amortization Depletion"
                ],
                period_date
            )

            if ebitda is None and ebit is not None and depreciation is not None:
                ebitda = ebit + depreciation

            # Historical share price
            historical_price = None

            if not historical_prices.empty:

                available_prices = historical_prices.loc[
                    historical_prices.index <= period_date
                ]

                if not available_prices.empty:
                    historical_price = float(
                        available_prices["Close"].iloc[-1]
                    )

            # Historical shares outstanding
            shares_outstanding = None

            if historical_shares is not None:

                available_shares = historical_shares.loc[
                    historical_shares.index <= period_date
                ]

                if not available_shares.empty:
                    shares_outstanding = float(
                        available_shares.iloc[-1]
                    )

            # Historical market capitalization
            market_cap = None

            if historical_price is not None and shares_outstanding is not None:
                market_cap = historical_price * shares_outstanding

            # Historical enterprise value
            enterprise_value = None

            if market_cap is not None and total_debt is not None:
                enterprise_value = (
                    market_cap + total_debt - (cash or 0)
                )

            results.append({
                "Ticker": ticker_symbol,
                "Fiscal Period End": period_date,
                "Revenue": revenue,
                "EBIT": ebit,
                "Gross Profit": gross_profit,
                "Free Cash Flow": free_cash_flow,
                "Net Income": net_income,
                "EBITDA": ebitda,
                "Shareholders' Equity": shareholders_equity,
                "Total Debt": total_debt,
                "Cash": cash,
                "Shares Outstanding": shares_outstanding,
                "Historical Share Price": historical_price,
                "Market Cap": market_cap,
                "Enterprise Value": enterprise_value
            })

        return pd.DataFrame(results)

    except Exception as error:
        print(f"Error retrieving historical data for {ticker_symbol}: {error}")
        return pd.DataFrame()
