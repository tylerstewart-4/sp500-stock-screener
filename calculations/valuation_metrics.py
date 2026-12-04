
def calculate_ebit_enterprise_yield(ebit, enterprise_value):
    """EBIT divided by Enterprise Value."""

    if ebit is None or enterprise_value is None or enterprise_value <= 0:
        return None

    return (ebit / enterprise_value) * 100


def calculate_gross_profits_yield(gross_profit, enterprise_value):
    """Gross Profit divided by Enterprise Value."""

    if gross_profit is None or enterprise_value is None or enterprise_value <= 0:
        return None

    return (gross_profit / enterprise_value) * 100


def calculate_fcf_yield(free_cash_flow, enterprise_value):
    """Free Cash Flow divided by Enterprise Value."""

    if free_cash_flow is None or enterprise_value is None or enterprise_value <= 0:
        return None

    return (free_cash_flow / enterprise_value) * 100


def calculate_earnings_yield(net_income, market_cap):
    """Net Income divided by Market Capitalization."""

    if net_income is None or market_cap is None or market_cap <= 0:
        return None

    return (net_income / market_cap) * 100


def calculate_ebitda_enterprise_yield(ebitda, enterprise_value):
    """EBITDA divided by Enterprise Value."""

    if ebitda is None or enterprise_value is None or enterprise_value <= 0:
        return None

    return (ebitda / enterprise_value) * 100


def calculate_roe(net_income, shareholders_equity):
    """Net Income divided by Shareholders' Equity."""

    if net_income is None or shareholders_equity is None or shareholders_equity == 0:
        return None

    return (net_income / shareholders_equity) * 100


def calculate_debt_to_ebitda(total_debt, ebitda):
    """Total Debt divided by EBITDA."""

    if total_debt is None or ebitda is None or ebitda <= 0:
        return None

    return total_debt / ebitda


def calculate_revenue_enterprise_yield(revenue, enterprise_value):
    """Revenue divided by Enterprise Value."""

    if revenue is None or enterprise_value is None or enterprise_value <= 0:
        return None

    return (revenue / enterprise_value) * 100


def calculate_all_metrics(company_data):
    """Calculate all eight financial metrics for a company."""

    enterprise_value = company_data.get("Enterprise Value")
    market_cap = company_data.get("Market Cap")
    net_income = company_data.get("Net Income")
    ebitda = company_data.get("EBITDA")
    shareholders_equity = company_data.get("Shareholders' Equity")
    total_debt = company_data.get("Total Debt")
    revenue = company_data.get("Revenue")

    return {
        "Ticker": company_data.get("Ticker"),

        # Valuation metrics
        "EBIT Enterprise Yield (%)": calculate_ebit_enterprise_yield(
            company_data.get("EBIT"), enterprise_value
        ),

        "Gross Profits Yield (%)": calculate_gross_profits_yield(
            company_data.get("Gross Profit"), enterprise_value
        ),

        "FCF Yield (%)": calculate_fcf_yield(
            company_data.get("Free Cash Flow"), enterprise_value
        ),

        "Earnings Yield (%)": calculate_earnings_yield(
            net_income, market_cap
        ),

        "EBITDA Enterprise Yield (%)": calculate_ebitda_enterprise_yield(
            ebitda, enterprise_value
        ),

        "Revenue Enterprise Yield (%)": calculate_revenue_enterprise_yield(
            revenue, enterprise_value
        ),

        # Profitability metric
        "ROE (%)": calculate_roe(
            net_income, shareholders_equity
        ),

        # Financial health metric
        "Debt-to-EBITDA (x)": calculate_debt_to_ebitda(
            total_debt, ebitda
        )
    }
