
import pandas as pd


def evaluate_company(
    company_metrics,
    thresholds,
    rule="all",
    minimum_passes=None
):
    """
    Evaluate a company using user-selected valuation metrics.

    thresholds:
        Dictionary containing selected metrics and
        their minimum acceptable percentages.

    rule:
        "all" = company must pass every selected metric.
        "minimum" = company must pass a minimum number
                    of selected metrics.
    """

    results = {
        "Ticker": company_metrics.get("Ticker")
    }

    passed = 0
    failed = 0
    missing = 0

    for metric, threshold in thresholds.items():

        value = company_metrics.get(metric)

        if value is None or pd.isna(value):
            status = "N/A"
            missing += 1

        elif value >= threshold:
            status = "PASS"
            passed += 1

        else:
            status = "FAIL"
            failed += 1

        results[metric] = value
        results[f"{metric} Status"] = status

    total_selected = len(thresholds)

    results["Metrics Passed"] = passed
    results["Metrics Failed"] = failed
    results["Metrics Missing"] = missing

    if total_selected == 0:
        results["Strategy Result"] = "NO METRICS SELECTED"

    elif rule == "all":

        if failed > 0:
            results["Strategy Result"] = "FAIL"

        elif missing > 0:
            results["Strategy Result"] = "INCOMPLETE"

        else:
            results["Strategy Result"] = "PASS"

    elif rule == "minimum":

        if minimum_passes is None:
            minimum_passes = 1

        if passed >= minimum_passes:
            results["Strategy Result"] = "PASS"

        elif passed + missing < minimum_passes:
            results["Strategy Result"] = "FAIL"

        else:
            results["Strategy Result"] = "INCOMPLETE"

    else:
        results["Strategy Result"] = "INVALID RULE"

    return results


def screen_companies(
    companies,
    thresholds,
    rule="all",
    minimum_passes=None
):
    """
    Screen multiple companies using the same strategy.
    """

    results = []

    for company in companies:

        result = evaluate_company(
            company,
            thresholds,
            rule,
            minimum_passes
        )

        results.append(result)

    return pd.DataFrame(results)

