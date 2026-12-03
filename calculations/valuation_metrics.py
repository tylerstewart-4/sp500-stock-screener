
def calculate_ebit_enterprise_yield(ebit, enterprise_value):
    """EBIT divided by Enterprise Value."""

    if ebit is None or not enterprise_value:
        return None

    return (ebit / enterprise_value) * 100


def calculate_gross_profits_yield(gross_profit, enterprise_value):
    """Gross Profit divided by Enterprise Value."""

    if gross_profit is None or not enterprise_value:
        return None

    return (gross_profit / enterprise_value) * 100


def calculate_fcf_yield(free_cash_flow, enterprise_value):
    """Free Cash Flow divided by Enterprise Value."""

    if free_cash_flow is None or not enterprise_value:
        return None

    return (free_cash_flow / enterprise_value) * 100


def calculate_all_metrics(company_data):
    """Calculate all three valuation yields for a company."""

    enterprise_value = company_data.get("Enterprise Value")

    return {
        "Ticker": company_data.get("Ticker"),
        "EBIT Enterprise Yield (%)": calculate_ebit_enterprise_yield(
            company_data.get("EBIT"), enterprise_value
        ),
        "Gross Profits Yield (%)": calculate_gross_profits_yield(
            company_data.get("Gross Profit"), enterprise_value
        ),
        "FCF Yield (%)": calculate_fcf_yield(
            company_data.get("Free Cash Flow"), enterprise_value
        )
    }
