import argparse

# Import augmented tool-layer abstractions (no direct SQL here)
from tools_augmented import (
    list_companies,
    find_company_id,
    list_statement_years,
    get_line_item_value,
    calculate_percentage_change,
)


def main():
    """Compute the percentage change in Celanese's R&D expense from 2015 to 2016
    using only the high-level tools exposed in tools_augmented.py.
    """

    parser = argparse.ArgumentParser(
        description="Correct plan (augmented DB): Celanese – % change R&D 2015→2016"
    )
    parser.add_argument(
        "--output",
        required=True,
        help="File where the answer string will be written",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the company in the database
    # ------------------------------------------------------------------
    # (The agent could discover candidates via list_companies(); we do so here
    # purely to demonstrate an additional hop even though we already know the
    # company name.)
    _all_companies = list_companies()  # not strictly necessary for the answer
    ce_id = find_company_id("Celanese")  # returns internal company_id (int)

    # ------------------------------------------------------------------
    # 2. Optional sanity-check – make sure the years we need exist
    # ------------------------------------------------------------------
    _years_available = list_statement_years(ce_id)  # again, extra hop / check
    if 2015 not in _years_available or 2016 not in _years_available:
        raise RuntimeError("Required fiscal years not present in the DB – synthetic DB corrupted?")

    # ------------------------------------------------------------------
    # 3. Retrieve the R&D expense figures (in USD millions) for 2015 & 2016
    # ------------------------------------------------------------------
    rd_2015 = get_line_item_value(ce_id, 2015, "Research and Development Expense")
    rd_2016 = get_line_item_value(ce_id, 2016, "Research and Development Expense")

    # ------------------------------------------------------------------
    # 4. Compute the percentage change (2016 vs. 2015)
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(rd_2015, rd_2016)

    # ------------------------------------------------------------------
    # 5. Format to one decimal place, append '%' sign
    # ------------------------------------------------------------------
    answer_str = f"{pct_change:.1f}%"  # expected: "-34.5%"

    # ------------------------------------------------------------------
    # 6. Persist answer so the evaluation harness can verify it
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
