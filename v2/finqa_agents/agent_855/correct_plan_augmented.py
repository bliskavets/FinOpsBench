import argparse
from tools_augmented import (
    search_indices,
    get_cumulative_value,
    list_year_end_dates,
    compute_return_percentage,
)


def _locate_sp500_id() -> int:
    """Return the *id* of the S&P 500 index using only the public tools."""
    # Step-1 ── fuzzy search to discover candidate indices that mention "500"
    candidates = search_indices("500")  # may return multiple rows
    # Pick the one whose *name* exactly matches (case-insensitive) "S&P 500"
    for rec in candidates:
        if rec["name"].lower() == "s&p 500":
            return rec["id"]
    raise RuntimeError("S&P 500 index not found via search_indices tool.")


def _choose_year_end_date(index_id: int, year: int) -> str:
    """Given an index id and a year, pick the ISO date string for 31-Dec-<year>."""
    # list_year_end_dates returns *all* 31-Dec dates available (may span many years)
    dates = list_year_end_dates(index_id)
    target = f"{year}-12-31"
    if target not in dates:
        raise ValueError(f"Date {target} not found for index_id={index_id}")
    return target


def main():
    parser = argparse.ArgumentParser(description="Derive the 5-year return of the S&P 500 index using the *augmented* tool-set.")
    parser.add_argument("--output", required=True, help="Where to write the final answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the index_id for the S&P 500 via a keyword search.
    # ------------------------------------------------------------------
    sp500_id = _locate_sp500_id()

    # ------------------------------------------------------------------
    # 2. Determine the exact year-end dates for 2010 and 2015 available in DB.
    # ------------------------------------------------------------------
    date_2010 = _choose_year_end_date(sp500_id, 2010)
    date_2015 = _choose_year_end_date(sp500_id, 2015)

    # ------------------------------------------------------------------
    # 3. Retrieve cumulative return values for the two endpoints.
    # ------------------------------------------------------------------
    initial_val = get_cumulative_value(sp500_id, date_2010)
    final_val = get_cumulative_value(sp500_id, date_2015)

    # ------------------------------------------------------------------
    # 4. Compute the 5-year percentage return.
    # ------------------------------------------------------------------
    pct_return = compute_return_percentage(initial_val, final_val)

    # ------------------------------------------------------------------
    # 5. Format exactly as expected (two decimals plus percent sign).
    # ------------------------------------------------------------------
    answer = f"{pct_return:.2f}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
