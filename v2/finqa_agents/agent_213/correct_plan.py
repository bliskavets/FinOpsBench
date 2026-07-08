import argparse
from pathlib import Path

# Import the toolbox functions that interact with the synthetic DB
from tools import (
    list_years_with_interest_income,
    get_interest_income,
    compute_percentage_change,
)


def main(output_path: str):
    """Compute the YoY growth rate of interest income 2017 vs 2016.

    The solution purposefully walks through several distinct steps so that a
    potential agent must chain multiple tool calls (instead of jumping
    straight to the answer) – thus satisfying the multi-hop requirement.
    """

    # ------------------------------------------------------------------
    # 1) Discover what years are available in the database.
    # ------------------------------------------------------------------
    years = list_years_with_interest_income()

    # We expect to have at least the two consecutive years of interest here.
    if 2017 not in years or 2016 not in years:
        raise ValueError("Missing expected years in synthetic DB: 2016/2017 not found.")

    # ------------------------------------------------------------------
    # 2) Retrieve the raw interest-income figures for each of the two years.
    # ------------------------------------------------------------------
    income_2017 = get_interest_income(2017)
    income_2016 = get_interest_income(2016)

    # ------------------------------------------------------------------
    # 3) Compute the percentage change (growth rate) from 2016 → 2017.
    # ------------------------------------------------------------------
    growth_rate_pct = compute_percentage_change(income_2017, income_2016, digits=1)

    # The expected answer format is a string such as "-3.5%" (with percent sign).
    answer = f"{growth_rate_pct}%"

    # ------------------------------------------------------------------
    # 4) Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    output_file = Path(output_path)
    output_file.write_text(answer, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Correct plan (non-augmented)")
    parser.add_argument("--output", required=True, help="Path where the answer should be written")
    args = parser.parse_args()

    main(args.output)
