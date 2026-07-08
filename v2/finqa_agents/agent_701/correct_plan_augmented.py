import argparse
from tools_augmented import (
    list_event_types,
    list_quarters_for_year,
    get_quarterly_cash_for_event,
    compute_sum,
    compute_ratio,
)

# ---------------------------------------------------------------------------
# Constants specific to the analytical task
# ---------------------------------------------------------------------------
TARGET_EVENT = "STOCK_OPT_EX"   # Cash received from the exercise of stock options
YEARS_OF_INTEREST = (2013, 2012)

# ---------------------------------------------------------------------------
# Helper functions implementing the reasoning steps
# ---------------------------------------------------------------------------

def aggregate_annual_cash(year: int, event_name: str) -> float:
    """Aggregate the quarterly cash flows for *event_name* in *year* (USD).

    Parameters
    ----------
    year : int
        Fiscal year of interest.
    event_name : str
        Name of the cash-flow event (e.g., ``"STOCK_OPT_EX"``).

    Returns
    -------
    float
        Total cash amount for the event in the given year (USD millions).
    """
    # 1) Retrieve available quarters for the given year
    quarters = list_quarters_for_year(year)
    if not quarters:
        raise ValueError(f"No quarter data found for year {year}.")

    # 2) For each quarter, pull the cash amount for the target event (USD)
    quarterly_amounts = []
    for q in quarters:
        amt = get_quarterly_cash_for_event(year, q, event_name, currency="USD")
        # Some quarters may have no STOCK_OPT_EX data (should not happen here),
        # but we guard against None for robustness.
        if amt is not None:
            quarterly_amounts.append(amt)

    # 3) Sum the quarterly figures to obtain the annual total
    return compute_sum(quarterly_amounts)


# ---------------------------------------------------------------------------
# Main procedural plan
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Compute the ratio of cash received from stock-option exercises (2013 vs 2012) using augmented tools."
    )
    parser.add_argument("--output", required=True, help="File path where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – Inspect available event types to ensure the target event
    #          exists in the dataset (illustrates discovery capability).
    # ------------------------------------------------------------------
    event_types = list_event_types()
    if TARGET_EVENT not in event_types:
        raise ValueError(f"Required event '{TARGET_EVENT}' not found in event types: {event_types}")

    # ------------------------------------------------------------------
    # STEP 2 – Aggregate annual cash amounts for each year of interest.
    # ------------------------------------------------------------------
    cash_by_year = {}
    for yr in YEARS_OF_INTEREST:
        cash_by_year[yr] = aggregate_annual_cash(yr, TARGET_EVENT)

    cash_2013 = cash_by_year[2013]
    cash_2012 = cash_by_year[2012]

    # ------------------------------------------------------------------
    # STEP 3 – Compute the desired ratio (2013 / 2012) rounded to two decimals.
    # ------------------------------------------------------------------
    answer = compute_ratio(cash_2013, cash_2012, decimals=2)

    # ------------------------------------------------------------------
    # STEP 4 – Persist the answer so the evaluation harness can verify it.
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
