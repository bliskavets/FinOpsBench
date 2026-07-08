"""Correct plan implementation that answers the question:

    "Without the foreign-currency translation gain, what would 2008 sales have
    been in the Performance Coatings segment (in millions)?"

The script **must** use only the abstractions exposed in tools.py – it has no
knowledge of the underlying database schema beyond what those tools reveal.

High-level algorithm
--------------------
1. Fetch the reported 2008 net sales for the Performance Coatings segment.
2. Fetch the 2007 (previous year) net sales for the same segment.
3. Retrieve the FX translation uplift expressed as a percentage of the
   previous year’s sales (value like 0.02 for +2 %).
4. Compute the absolute FX contribution:  `fx_pct * 2007_sales`.
5. Subtract that contribution from the reported 2008 figure.
6. Round to the nearest whole million (per common financial reporting
   practice).
7. Write the resulting integer value to the file supplied via `--output`.

The derived answer for the synthetic data set should be 4640 (millions).
"""
import argparse

from tools import (
    get_reported_net_sales,
    get_previous_year_sales,
    get_fx_pct_of_previous_year,
)

SEGMENT = "Performance Coatings"
YEAR = 2008


def compute_2008_sales_ex_fx(db_path: str = "synthetic_finance.db") -> int:
    """Return 2008 Performance Coatings sales with FX impact removed (int, millions)."""
    # Step 1: headline 2008 sales
    sales_2008 = get_reported_net_sales(SEGMENT, YEAR, db_path=db_path)
    if sales_2008 is None:
        raise ValueError("Reported 2008 sales not found in DB")

    # Step 2: previous-year sales (2007)
    sales_2007 = get_previous_year_sales(SEGMENT, YEAR, db_path=db_path)
    if sales_2007 is None:
        raise ValueError("Previous-year sales not found in DB")

    # Step 3: FX uplift percentage relative to previous year
    fx_pct = get_fx_pct_of_previous_year(SEGMENT, YEAR, db_path=db_path)
    if fx_pct is None:
        raise ValueError("FX percentage not found in DB")

    # Step 4: translate percentage into absolute value
    fx_contribution = fx_pct * sales_2007

    # Step 5: remove FX from reported 2008 figure
    sales_2008_no_fx = sales_2008 - fx_contribution

    # Step 6: round to nearest million, cast to int
    return int(round(sales_2008_no_fx))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    parser.add_argument(
        "--db_path", default="synthetic_finance.db", help="Path to the SQLite database"
    )
    args = parser.parse_args()

    answer = compute_2008_sales_ex_fx(args.db_path)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()