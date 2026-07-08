import argparse
from typing import List

from tools_augmented import (
    get_company_id_from_ticker,
    get_year_id_from_calendar_year,
    get_share_repurchase_millions_by_ids,
)

# ---------------------------------------------------------------------------
# Correct plan (augmented DB)
# ---------------------------------------------------------------------------
# 1. Resolve Goldman Sachs' ticker ("GS") to its surrogate *company_id*.
# 2. For each of the calendar years mentioned in the question (2016, 2015,
#    2014) obtain the corresponding *year_id* from the dim_year table.
# 3. Use the pair (company_id, year_id) to query the fact table via the
#    low-level tool `get_share_repurchase_millions_by_ids`.
# 4. Accumulate (sum) the three yearly amounts and round to one decimal place
#    because the underlying data carry a single decimal.
# 5. Emit the result as a string to the path passed via --output.
# ---------------------------------------------------------------------------

YEARS_OF_INTEREST: List[int] = [2016, 2015, 2014]
TICKER = "GS"


def compute_total_repurchase(ticker: str, years: List[int]) -> float:
    """Compute the aggregate share repurchase figure (in millions).

    Parameters
    ----------
    ticker : str
        The stock ticker symbol (e.g. "GS").
    years : List[int]
        List of calendar years to include in the sum.

    Returns
    -------
    float
        The total number of shares repurchased across *years*, rounded to
        one decimal place.
    """
    company_id = get_company_id_from_ticker(ticker)

    total = 0.0
    for yr in years:
        year_id = get_year_id_from_calendar_year(yr)
        shares_mm = get_share_repurchase_millions_by_ids(company_id, year_id)
        total += shares_mm

    return round(total, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = compute_total_repurchase(TICKER, YEARS_OF_INTEREST)

    with open(args.output, "w") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
