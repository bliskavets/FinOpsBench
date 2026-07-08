import argparse
from decimal import Decimal, ROUND_HALF_UP
import tools_augmented as tools

"""
Correct plan (augmented environment)
-----------------------------------
Goal: compute what percentage of the company’s total 2018 share-repurchases
occurred in the fourth quarter (Oct–Dec).

Reasoning chain implemented below:
1. Identify the company inside the database.
2. Retrieve its buy-back programme(s) – we expect exactly one for the synthetic
   scenario, but the code is generic enough to pick the first programme that
   spans 2018.
3. Obtain the total number of shares repurchased in 2018 from financial_summary.
4. For each Q4 month aggregate the shares in repurchase_batches via the helper
   tool; sum them up to obtain Q4 total.
5. Compute (Q4 / total_year) * 100 and round to one decimal place using
   conventional ROUND_HALF_UP rounding.
6. Write the percentage with a trailing % sign into the requested output file.
"""


def select_program_for_2018(programs):
    """Pick the first programme whose date range covers the year 2018."""
    for prg in programs:
        if (prg["start_date"] <= "2018-01-01") and (prg["end_date"] >= "2018-12-31"):
            return prg["program_id"]
    raise ValueError("No buy-back programme covering 2018 found")


def compute_q4_percentage():
    # 1. Resolve the company id
    company_id = tools.lookup_company_id("UPC Corp")

    # 2. Select an appropriate buy-back programme
    programmes = tools.list_buyback_programs(company_id)
    programme_id = select_program_for_2018(programmes)

    # 3. Fetch yearly total
    total_year_shares = tools.get_yearly_shares_repurchased(company_id, 2018)

    # 4. Aggregate Q4 months
    q4_months = tools.list_q4_months()
    q4_total = sum(
        tools.get_monthly_shares_for_program(programme_id, 2018, m) for m in q4_months
    )

    # 5. Compute percentage and round
    percent = (Decimal(q4_total) / Decimal(total_year_shares)) * Decimal(100)
    percent = percent.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{percent}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    answer = compute_q4_percentage()

    with open(args.output, "w") as f:
        f.write(answer)

    # Optional console output for debugging
    print(answer)


if __name__ == "__main__":
    main()
