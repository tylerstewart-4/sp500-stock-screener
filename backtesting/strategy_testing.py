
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
