import argparse
from tools import (
    list_available_rd_years,
    get_rd_expense_for_year,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage change in R&D expense from 2015 to 2016 using officially exposed tools."
    )
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Discover which fiscal years are present in the database.
    #    (Not strictly needed for the mathematical computation itself,
    #    but it demonstrates a realistic multi-hop tool usage pattern.)
    # ------------------------------------------------------------------
    available_years = list_available_rd_years()
    if 2015 not in available_years or 2016 not in available_years:
        raise ValueError("Required fiscal years are missing from the database.")

    # ------------------------------------------------------------------
    # 2. Retrieve the R&D expense figures (in millions USD) for 2015 and 2016.
    # ------------------------------------------------------------------
    expense_2015 = get_rd_expense_for_year(2015)
    expense_2016 = get_rd_expense_for_year(2016)

    # ------------------------------------------------------------------
    # 3. Compute the percentage change from 2015 to 2016.
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(expense_2015, expense_2016)

    # ------------------------------------------------------------------
    # 4. Format answer with one decimal place to match expected style.
    # ------------------------------------------------------------------
    answer = f"{pct_change:.1f}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
